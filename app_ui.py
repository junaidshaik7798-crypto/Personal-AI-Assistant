"""
Streamlit UI for AI Personal Assistant.
A modern, fully-functional web interface for managing tasks, sorting emails, and summarizing meetings.
"""

import streamlit as st
from datetime import datetime, timedelta
from config import settings
from modules.task_scheduler import (
    add_task, list_tasks, complete_task, delete_task, due_today_or_overdue
)
from modules.email_manager import classify_and_draft, fetch_emails, CATEGORIES
from modules.meeting_summarizer import summarize_transcript
from modules.document_generator import generate_document
import io

# Page configuration
st.set_page_config(
    page_title="AI Personal Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main {
        padding: 2rem 1rem;
    }
    .task-card {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 0.5rem;
    }
    .urgent {
        background-color: #ffe6e6;
        border-left: 4px solid #ff4444;
    }
    .high {
        background-color: #fff4e6;
        border-left: 4px solid #ff9800;
    }
    .medium {
        background-color: #e6f3ff;
        border-left: 4px solid #2196f3;
    }
    .low {
        background-color: #e6ffe6;
        border-left: 4px solid #4caf50;
    }
    .success-box {
        background-color: #d4edda;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
        margin: 1rem 0;
    }
    </style>
    """, unsafe_allow_html=True)


@st.cache_resource
def init_session_state():
    """Initialize session state variables."""
    if "tasks_refreshed" not in st.session_state:
        st.session_state.tasks_refreshed = False
    if "email_classified" not in st.session_state:
        st.session_state.email_classified = False
    if "summary_generated" not in st.session_state:
        st.session_state.summary_generated = False


init_session_state()


def render_task_card(task):
    """Render a task card with styling."""
    priority_colors = {
        "high": "🔴",
        "medium": "🟡",
        "low": "🟢"
    }
    
    col1, col2, col3, col4 = st.columns([0.5, 3, 1.5, 1])
    
    with col1:
        st.write(priority_colors.get(task.priority, "⚪"))
    
    with col2:
        status = "✅" if task.done else "⭕"
        due_text = f" | Due: {task.due_date}" if task.due_date else ""
        st.write(f"{status} {task.title}{due_text}")
    
    with col3:
        st.write(f"`{task.priority.upper()}`")
    
    with col4:
        col_complete, col_delete = st.columns(2)
        with col_complete:
            if not task.done and st.button("✓", key=f"complete_{task.id}", help="Mark complete"):
                if complete_task(task.id):
                    st.session_state.tasks_refreshed = not st.session_state.tasks_refreshed
                    st.rerun()
        with col_delete:
            if st.button("🗑", key=f"delete_{task.id}", help="Delete task"):
                if delete_task(task.id):
                    st.session_state.tasks_refreshed = not st.session_state.tasks_refreshed
                    st.rerun()


def page_tasks():
    """Task Management page with full functionality."""
    st.header("📋 Task Manager")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        total_tasks = len(list_tasks(include_done=True))
        st.metric("📊 Total Tasks", total_tasks)
    
    with col2:
        active_tasks = len(list_tasks(include_done=False))
        st.metric("✏️ Active Tasks", active_tasks)
    
    with col3:
        overdue = due_today_or_overdue()
        st.metric("⚠️ Due Today/Overdue", len(overdue))
    
    st.divider()
    
    # Add new task section
    with st.expander("➕ Add New Task", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            task_title = st.text_input("Task Title", placeholder="Enter task description", key="task_title_input")
            priority = st.selectbox("Priority", ["low", "medium", "high"], key="priority_select")
        
        with col2:
            due_date = st.date_input("Due Date (optional)", value=None, key="due_date_input")
            add_button = st.button("➕ Add Task", type="primary", use_container_width=True)
        
        if add_button and task_title.strip():
            try:
                due_date_str = due_date.isoformat() if due_date else None
                new_task = add_task(task_title, priority=priority, due_date=due_date_str)
                st.success(f"✅ Task added successfully: **{new_task.title}**")
                st.session_state.tasks_refreshed = not st.session_state.tasks_refreshed
                st.balloons()
                st.rerun()
            except Exception as e:
                st.error(f"❌ Error adding task: {e}")
        elif add_button:
            st.warning("⚠️ Please enter a task title")
    
    st.subheader("Active Tasks")
    
    tasks = list_tasks(include_done=False)
    
    if tasks:
        for task in tasks:
            render_task_card(task)
    else:
        st.info("🎉 No active tasks! You're all caught up.")
    
    # Show completed tasks in expander
    if st.checkbox("Show completed tasks", key="show_completed"):
        st.subheader("✅ Completed Tasks")
        completed = [t for t in list_tasks(include_done=True) if t.done]
        if completed:
            for task in completed:
                st.markdown(f"~~{task.title}~~ ✅ (Completed on {task.created_at[:10]})")
        else:
            st.info("No completed tasks yet")


def page_emails():
    """Email Sorting page with instant classification."""
    st.header("📧 Email Sorting & Classification")
    
    st.info("""
    🔍 **How it works:** Select an email from your inbox and get instant AI-powered classification 
    with a suggested reply if needed.
    """)
    
    # Fetch emails
    try:
        demo_emails = fetch_emails(limit=10)
    except Exception as e:
        st.error(f"❌ Error fetching emails: {e}")
        return
    
    if not demo_emails:
        st.warning("📭 No emails available")
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📥 Inbox")
        selected_email_idx = st.selectbox(
            "Select an email to classify",
            range(len(demo_emails)),
            format_func=lambda i: f"{demo_emails[i]['from'][:25]}... - {demo_emails[i]['subject'][:35]}..."
        )
        
        selected_email = demo_emails[selected_email_idx]
    
    with col2:
        st.subheader("✉️ Email Details")
        st.write(f"📨 **From:** {selected_email['from']}")
        st.write(f"📌 **Subject:** {selected_email['subject']}")
        
        # Show email body in expandable section
        with st.expander("📄 View Full Email Body"):
            st.write(selected_email['body'])
    
    st.divider()
    
    col1, col2 = st.columns([1, 4])
    
    with col1:
        if st.button("🔍 Classify Now", type="primary", use_container_width=True):
            with st.spinner("🤖 Analyzing email..."):
                try:
                    result = classify_and_draft(selected_email)
                    st.session_state.email_classified = True
                    st.session_state.classified_result = result
                except Exception as e:
                    st.error(f"❌ Error classifying email: {str(e)}")
    
    if st.session_state.get("email_classified"):
        result = st.session_state.get("classified_result")
        
        st.markdown("---")
        st.subheader("📊 Classification Result")
        
        col1, col2 = st.columns(2)
        
        with col1:
            category_colors = {
                "urgent": "🔴",
                "meeting": "📅",
                "newsletter": "📰",
                "spam": "⛔",
                "general": "💬"
            }
            emoji = category_colors.get(result.category, "❓")
            st.success(f"{emoji} **Category:** `{result.category.upper()}`")
        
        with col2:
            st.info(f"✓ Classification complete at {datetime.now().strftime('%H:%M:%S')}")
        
        if result.suggested_reply:
            st.subheader("📝 Suggested Reply")
            st.text_area(
                "Reply Draft",
                value=result.suggested_reply,
                height=150,
                disabled=True,
                key="reply_draft"
            )
            
            # Copy button
            col1, col2 = st.columns(2)
            with col1:
                st.button("📋 Copy Reply", key="copy_reply")
            with col2:
                st.button("✉️ Send Reply", key="send_reply")
        else:
            st.info("ℹ️ **No reply needed** - This email requires no response")


def page_meetings():
    """Meeting Summarizer page with instant results."""
    st.header("🤝 Meeting Summarizer")
    
    st.markdown("""
    📝 **How it works:** Paste your meeting transcript or notes below, and AI will generate 
    a structured summary with key points, decisions, and action items automatically.
    """)
    
    st.divider()
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        transcript = st.text_area(
            "Paste meeting transcript or notes",
            placeholder="Paste your meeting notes, transcript, or recording summary here...",
            height=250,
            key="transcript_input"
        )
    
    with col2:
        st.write("**Tips:**")
        st.caption("✓ Include speaker names")
        st.caption("✓ Include timestamps")
        st.caption("✓ Mention decisions")
        st.caption("✓ List action items")
    
    st.divider()
    
    col1, col2 = st.columns([1, 4])
    
    with col1:
        if st.button("📊 Generate Summary", type="primary", use_container_width=True):
            if transcript.strip():
                with st.spinner("🤖 Generating summary..."):
                    try:
                        summary = summarize_transcript(transcript)
                        st.session_state.summary_generated = True
                        st.session_state.meeting_summary = summary
                    except Exception as e:
                        st.error(f"❌ Error generating summary: {str(e)}")
            else:
                st.warning("⚠️ Please paste a meeting transcript first")
    
    if st.session_state.get("summary_generated"):
        summary = st.session_state.get("meeting_summary")
        
        st.markdown("---")
        st.subheader("📄 Generated Summary")
        
        # Display summary in markdown
        st.markdown(summary.markdown)
        
        st.divider()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.download_button(
                "📥 Download as Markdown",
                data=summary.markdown,
                file_name=f"meeting_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                use_container_width=True
            )
        
        with col2:
            st.button("📋 Copy to Clipboard", use_container_width=True)
        
        with col3:
            st.button("📤 Share Summary", use_container_width=True)


def page_document_generator():
    """Document Generation page with instant creation."""
    st.header("📄 Document Generator")
    
    st.markdown("""
    Generate professional documents instantly using AI. Choose a document type and provide details.
    """)
    
    st.divider()
    
    col1, col2 = st.columns(2)
    
    with col1:
        doc_type = st.selectbox(
            "📋 Document Type",
            ["Report", "Resume", "Meeting Minutes", "Project Proposal", "Summary Notes"]
        )
    
    with col2:
        template = st.selectbox(
            "📐 Template Style",
            ["Professional", "Casual", "Technical", "Academic"]
        )
    
    col1, col2 = st.columns(2)
    
    with col1:
        title = st.text_input("Document Title", placeholder="Enter title", key="doc_title")
    
    with col2:
        author = st.text_input("Author Name", placeholder="Enter your name", key="doc_author")
    
    content = st.text_area(
        "Content",
        placeholder=f"Describe what you want in the {doc_type.lower()}... Be as detailed as possible for better results.",
        height=250,
        key="doc_content"
    )
    
    st.divider()
    
    col1, col2 = st.columns([1, 4])
    
    with col1:
        if st.button("🔨 Generate", type="primary", use_container_width=True):
            if title and content:
                with st.spinner(f"🤖 Generating {doc_type}..."):
                    try:
                        # Generate document
                        doc_bytes = generate_document(
                            title=title,
                            author=author,
                            content=content,
                            doc_type=doc_type
                        )
                        
                        st.session_state.doc_generated = True
                        st.session_state.doc_bytes = doc_bytes
                        st.session_state.doc_filename = f"{title.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.docx"
                        st.success(f"✅ {doc_type} generated successfully!")
                        st.balloons()
                    except Exception as e:
                        st.error(f"❌ Error generating document: {str(e)}")
            else:
                st.warning("⚠️ Please fill in all fields")
    
    if st.session_state.get("doc_generated"):
        st.divider()
        st.subheader("📥 Download Your Document")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.download_button(
                "📥 Download as DOCX",
                data=st.session_state.doc_bytes,
                file_name=st.session_state.doc_filename,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True
            )
        
        with col2:
            st.button("🔄 Generate Another", use_container_width=True)


def main():
    """Main application."""
    
    # Sidebar
    with st.sidebar:
        st.title("🤖 AI Personal Assistant")
        st.divider()
        
        # Navigation
        pages = {
            "📋 Tasks": "tasks",
            "📧 Emails": "emails",
            "🤝 Meetings": "meetings",
            "📄 Documents": "documents",
            "⚙️ Settings": "settings"
        }
        
        selected_page = st.radio("Navigation", list(pages.keys()))
        page_key = pages[selected_page]
        
        st.divider()
        
        # Quick stats
        st.subheader("📊 Quick Stats")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Tasks", len(list_tasks(include_done=False)))
        with col2:
            st.metric("Overdue", len(due_today_or_overdue()))
        
        st.divider()
        
        # About section
        st.subheader("ℹ️ About")
        st.markdown("""
        **AI Personal Assistant** automates your daily work tasks:
        
        - ✅ Manage tasks
        - 📧 Sort & reply to emails
        - 📝 Summarize meetings
        - 📄 Generate documents
        
        *Powered by Claude AI*
        """)
        
        st.divider()
        
        # API Status
        st.subheader("🔌 API Status")
        if settings.anthropic_api_key:
            st.success("✅ Claude API Connected")
        else:
            st.warning("⚠️ API Key not configured")
            st.caption("Set `ANTHROPIC_API_KEY` in .env")
    
    # Main content
    if page_key == "tasks":
        page_tasks()
    elif page_key == "emails":
        page_emails()
    elif page_key == "meetings":
        page_meetings()
    elif page_key == "documents":
        page_document_generator()
    elif page_key == "settings":
        st.header("⚙️ Settings")
        
        st.subheader("🔐 API Configuration")
        col1, col2 = st.columns(2)
        
        with col1:
            api_status = "✅ Configured" if settings.anthropic_api_key else "⚠️ Not Configured"
            st.write(f"**Anthropic API Key:** {api_status}")
        
        with col2:
            model_status = settings.claude_model
            st.write(f"**Model:** `{model_status}`")
        
        st.divider()
        
        st.subheader("📧 Email Configuration")
        if settings.has_email_credentials:
            st.success("✅ Email credentials configured (IMAP/SMTP)")
        else:
            st.info("ℹ️ Email features running in demo mode")
            st.caption("Configure IMAP and SMTP in .env for real inbox access")
        
        st.divider()
        
        st.subheader("📂 Data Storage")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Tasks stored:** `data/tasks.json`")
        with col2:
            tasks_count = len(list_tasks(include_done=True))
            st.write(f"**Total tasks:** `{tasks_count}`")
        
        st.divider()
        
        st.subheader("🎯 About This App")
        st.markdown("""
        **Version:** 2.0 (Streamlit Edition)  
        **Last Updated:** 2026-07-04  
        **Features:** Task Management, Email Classification, Meeting Summarization, Document Generation  
        **Built with:** Streamlit, Claude AI, Python
        """)
    
    # Footer
    st.divider()
    col1, col2, col3 = st.columns(3)
    with col1:
        st.caption("🚀 Shaik 2.0")
    with col2:
        st.caption("Powered by Junaid's Studio")
    with col3:
        st.caption("Made with Mind")


if __name__ == "__main__":
    main()

