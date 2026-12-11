
import sys
from pathlib import Path

# Make the src directory importable.
ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR / "src"))

import pandas as pd
import streamlit as st

from osii.analyzer import IssueAnalyzer
from osii.storage import IssueStorage
from osii.models import Issue
from osii.classifier import classify_issues
from osii.prioritizer import prioritize_issues
from osii.duplicate_detector import find_duplicate_candidates
from osii.app_utils import (
    cancel_repository_deletion,
    finish_repository_deletion,
    matches_issue_search,
    parse_datetime,
    request_repository_deletion,
)


st.set_page_config(
    page_title="OpenSource Issue Intelligence",
    page_icon="🔎",
    layout="wide",
)

st.title("OpenSource Issue Intelligence")
st.caption(
    "Analyze GitHub repository issues using transparent "
    "classification, priority scoring, and duplicate detection."
)


@st.cache_resource
def get_analyzer():
    return IssueAnalyzer()


@st.cache_resource
def get_storage():
    return IssueStorage()


analyzer = get_analyzer()
storage = get_storage()


if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None

if "delete_confirmation" not in st.session_state:
    st.session_state.delete_confirmation = None


# Repository input
st.sidebar.header("Repository Analysis")

repo_input = st.sidebar.text_input(
    "GitHub repository",
    placeholder="owner/repository",
)

max_pages = st.sidebar.slider(
    "Maximum pages to fetch",
    min_value=1,
    max_value=10,
    value=5,
)

st.sidebar.caption(
    "Each page contains up to 100 issues. "
    "Public repositories do not require a token."
)

if st.sidebar.button("Fetch and Analyze", type="primary"):
    if not repo_input.strip():
        st.sidebar.error("Enter a GitHub repository.")
    else:
        try:
            with st.spinner("Fetching and analyzing issues..."):
                result = analyzer.analyze_repository(
                    repo_input,
                    max_pages=max_pages,
                )

                st.session_state.analysis_result = result

            st.sidebar.success(
                f"Analyzed {result['total_issues']} issues."
            )

        except (ValueError, Exception) as exc:
            st.sidebar.error(str(exc))


result = st.session_state.analysis_result


# Previously saved repository data
st.sidebar.divider()
st.sidebar.subheader("Saved Repository")

saved_repos = storage.list_repositories()

if saved_repos:
    st.sidebar.caption(f"Found {len(saved_repos)} saved repository(s).")

    selected_repo = st.sidebar.selectbox(
        "Select a repository",
        options=saved_repos,
        index=None,
        placeholder="Choose a repository...",
    )

    if st.sidebar.button("Load Selected Repository"):
        if selected_repo:
            try:
                saved_issues = storage.load_issues(selected_repo)

                if saved_issues:
                    # Convert saved dicts back to Issue objects for analysis
                    issue_objects = []
                    for item in saved_issues:
                        issue = Issue(
                            id=item["id"],
                            number=item["number"],
                            title=item["title"],
                            body=item["body"],
                            state=item["state"],
                            html_url=item["html_url"],
                            author=item["author"],
                            labels=item["labels"],
                            comments=item["comments"],
                            reactions=item["reactions"],
                            created_at=parse_datetime(item.get("created_at")),
                            updated_at=parse_datetime(item.get("updated_at")),
                            category=item.get("category", "other"),
                            priority_score=item.get("priority_score", 0),
                            priority_level=item.get("priority_level", "Low"),
                        )
                        issue_objects.append(issue)

                    # Run duplicate detection on loaded issues
                    duplicates = find_duplicate_candidates(issue_objects)

                    st.session_state.analysis_result = {
                        "repository": selected_repo,
                        "issues": issue_objects,
                        "duplicates": duplicates,
                        "total_issues": len(issue_objects),
                        "saved_count": len(issue_objects),
                        "insights": analyzer._generate_insights(issue_objects),
                    }
                    st.rerun()
                else:
                    st.sidebar.warning("No saved issues found.")

            except Exception as exc:
                st.sidebar.error(str(exc))

    st.sidebar.divider()

    # Show confirmation dialog if pending
    if st.session_state.delete_confirmation:
        st.sidebar.warning(
            f"Are you sure you want to delete all saved data for "
            f"'{st.session_state.delete_confirmation}'?"
        )
        col1, col2 = st.sidebar.columns(2)
        if col1.button("Confirm Delete", key="confirm_delete"):
            try:
                repo_to_delete = st.session_state.delete_confirmation
                deleted = storage.delete_repository(repo_to_delete)
                if deleted > 0:
                    st.sidebar.success(f"Deleted {deleted} issue records.")
                else:
                    st.sidebar.warning("No records to delete.")
                finish_repository_deletion(
                    st.session_state, repo_to_delete, deleted
                )
                st.rerun()
            except Exception as exc:
                st.sidebar.error(str(exc))
                cancel_repository_deletion(st.session_state)
        if col2.button("Cancel", key="cancel_delete"):
            cancel_repository_deletion(st.session_state)
            st.rerun()
    else:
        if st.sidebar.button("Delete Selected Repository"):
            if selected_repo:
                request_repository_deletion(
                    st.session_state, selected_repo
                )
                st.rerun()
else:
    st.sidebar.caption("No saved repositories found.")

st.sidebar.divider()
st.sidebar.subheader("Load by Name")

saved_repo = st.sidebar.text_input(
    "Load saved analysis",
    key="saved_repo_input",
    placeholder="owner/repository",
)

if st.sidebar.button("Load Saved Issues"):
    if saved_repo.strip():
        try:
            owner, repo = analyzer.github.parse_repository(saved_repo)
            repository = f"{owner}/{repo}"

            saved_issues = storage.load_issues(repository)

            if saved_issues:
                # Convert saved dicts back to Issue objects for analysis
                issue_objects = []
                for item in saved_issues:
                    issue = Issue(
                        id=item["id"],
                        number=item["number"],
                        title=item["title"],
                        body=item["body"],
                        state=item["state"],
                        html_url=item["html_url"],
                        author=item["author"],
                        labels=item["labels"],
                        comments=item["comments"],
                        reactions=item["reactions"],
                        created_at=parse_datetime(item.get("created_at")),
                        updated_at=parse_datetime(item.get("updated_at")),
                        category=item.get("category", "other"),
                        priority_score=item.get("priority_score", 0),
                        priority_level=item.get("priority_level", "Low"),
                    )
                    issue_objects.append(issue)

                # Run duplicate detection on loaded issues
                duplicates = find_duplicate_candidates(issue_objects)

                st.session_state.analysis_result = {
                    "repository": repository,
                    "issues": issue_objects,
                    "duplicates": duplicates,
                    "total_issues": len(issue_objects),
                    "saved_count": len(issue_objects),
                    "insights": analyzer._generate_insights(issue_objects),
                }
                st.rerun()
            else:
                st.sidebar.warning("No saved issues found.")

        except Exception as exc:
            st.sidebar.error(str(exc))


if result is None:
    st.info(
        "Enter a public GitHub repository in the sidebar "
        "and select Fetch and Analyze to begin."
    )

    st.markdown("### What this application analyzes")
    col1, col2, col3 = st.columns(3)

    col1.metric("Classification", "5 categories")
    col2.metric("Priority scoring", "0–100")
    col3.metric("Duplicate detection", "TF-IDF")

    st.stop()


# Convert Issue objects or stored dictionaries into a DataFrame.
issues = result["issues"]

if issues and not isinstance(issues[0], dict):
    issue_records = [
        {
            "Number": issue.number,
            "Title": issue.title,
            "Body": issue.body,
            "Category": issue.category,
            "Priority": issue.priority_level,
            "Score": issue.priority_score,
            "Author": issue.author,
            "Comments": issue.comments,
            "Reactions": issue.reactions,
            "Labels": ", ".join(issue.labels),
            "URL": issue.html_url,
            "Created": issue.created_at,
        }
        for issue in issues
    ]
else:
    issue_records = [
        {
            "Number": issue["number"],
            "Title": issue["title"],
            "Body": issue.get("body", ""),
            "Category": issue.get("category", "other"),
            "Priority": issue.get("priority_level", "Low"),
            "Score": issue.get("priority_score", 0),
            "Author": issue.get("author", "unknown"),
            "Comments": issue.get("comments", 0),
            "Reactions": issue.get("reactions", 0),
            "Labels": ", ".join(issue.get("labels", [])),
            "URL": issue.get("html_url", ""),
            "Created": issue.get("created_at"),
        }
        for issue in issues
    ]


df = pd.DataFrame(issue_records)

st.subheader(f"Repository: {result['repository']}")

# Summary metrics
total = len(df)
critical = int((df["Priority"] == "Critical").sum())
high = int((df["Priority"] == "High").sum())
medium = int((df["Priority"] == "Medium").sum())
low = int((df["Priority"] == "Low").sum())

metric1, metric2, metric3, metric4, metric5 = st.columns(5)

metric1.metric("Total Issues", total)
metric2.metric("Critical", critical)
metric3.metric("High", high)
metric4.metric("Medium", medium)
metric5.metric("Low", low)

# Show additional insights if available
insights = result.get("insights")
if insights:
    st.divider()
    st.subheader("Repository Insights")

    col1, col2, col3 = st.columns(3)
    col1.metric("Avg Comments", insights.get("avg_comments", 0))
    col2.metric("Avg Reactions", insights.get("avg_reactions", 0))

    if insights.get("top_contributors"):
        st.markdown("**Top Contributors**")
        contributor_df = pd.DataFrame(insights["top_contributors"])
        if not contributor_df.empty:
            st.dataframe(
                contributor_df,
                use_container_width=True,
                hide_index=True,
            )

st.divider()


# Charts
if not df.empty:
    left, right = st.columns(2)

    with left:
        st.subheader("Issue Categories")
        category_counts = df["Category"].value_counts()
        st.bar_chart(category_counts)

    with right:
        st.subheader("Priority Distribution")
        priority_counts = (
            df["Priority"]
            .value_counts()
            .reindex(
                ["Critical", "High", "Medium", "Low"],
                fill_value=0,
            )
        )
        st.bar_chart(priority_counts)


# Issue explorer
st.divider()
st.subheader("Issue Explorer")

search_text = st.text_input(
    "Search issues (title, body, labels)",
    placeholder="Enter a keyword...",
)

categories = sorted(df["Category"].dropna().unique().tolist())

selected_categories = st.multiselect(
    "Filter by category",
    categories,
    default=categories,
)

priorities = ["Critical", "High", "Medium", "Low"]

selected_priorities = st.multiselect(
    "Filter by priority",
    priorities,
    default=priorities,
)

filtered = df[
    df["Category"].isin(selected_categories)
    & df["Priority"].isin(selected_priorities)
].copy()

if search_text:
    search_mask = filtered.apply(
        lambda issue: matches_issue_search(
            issue["Title"],
            issue["Body"],
            issue["Labels"],
            search_text,
        ),
        axis=1,
    )
    filtered = filtered[search_mask]

display_columns = [
    "Number",
    "Title",
    "Category",
    "Priority",
    "Score",
    "Author",
    "Comments",
    "Labels",
]

st.caption(f"Showing {len(filtered)} of {total} issues.")

st.dataframe(
    filtered[display_columns],
    use_container_width=True,
    hide_index=True,
)

if not filtered.empty:
    st.download_button(
        "Download filtered issues as CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="osii_issues.csv",
        mime="text/csv",
    )


# Duplicate candidates
st.divider()
st.subheader("Potential Duplicate Issues")

st.caption(
    "Similarity scores are heuristic signals. "
    "Review candidates manually; no issues are automatically closed."
)

duplicates = result.get("duplicates", [])

if duplicates:
    duplicate_df = pd.DataFrame(duplicates)
    st.dataframe(
        duplicate_df,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No duplicate candidates available for this analysis.")

st.caption(
    f"Saved {result.get('saved_count', 0)} issue records to local SQLite storage."
)
