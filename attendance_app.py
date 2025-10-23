import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
from datetime import datetime

# -----------------------------------
# PAGE CONFIG
# -----------------------------------
st.set_page_config(page_title="Student Attendance Management System", page_icon="🎓", layout="wide")

# -----------------------------------
# DATABASE FUNCTIONS
# -----------------------------------
conn = sqlite3.connect("attendance.db")
c = conn.cursor()

def create_tables():
    c.execute('''CREATE TABLE IF NOT EXISTS students (
                    student_id TEXT PRIMARY KEY,
                    name TEXT,
                    department TEXT,
                    level TEXT
                )''')

    c.execute('''CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT,
                    course TEXT,
                    date TEXT,
                    status TEXT,
                    FOREIGN KEY(student_id) REFERENCES students(student_id)
                )''')
    conn.commit()

def add_student(student_id, name, department, level):
    c.execute("INSERT OR IGNORE INTO students (student_id, name, department, level) VALUES (?, ?, ?, ?)",
              (student_id, name, department, level))
    conn.commit()

def get_students():
    c.execute("SELECT * FROM students")
    return c.fetchall()

def mark_attendance(student_id, course, date, status):
    c.execute("INSERT INTO attendance (student_id, course, date, status) VALUES (?, ?, ?, ?)",
              (student_id, course, date, status))
    conn.commit()

def get_attendance():
    query = '''
        SELECT s.student_id, s.name, s.department, s.level, a.course, a.date, a.status
        FROM attendance a
        JOIN students s ON s.student_id = a.student_id
        ORDER BY a.date DESC
    '''
    df = pd.read_sql_query(query, conn)
    df["date"] = pd.to_datetime(df["date"])
    return df

create_tables()

# -----------------------------------
# SIDEBAR NAVIGATION
# -----------------------------------
st.sidebar.title("🎓 Student Attendance System")
menu = st.sidebar.radio("Navigate", ["🏠 Home", "➕ Add Student", "🗓️ Mark Attendance", "📋 View Records", "📊 Analytics Dashboard", "📈 Reports"])
st.sidebar.image("university_logo.png.jfif")
# -----------------------------------
# HOME
# -----------------------------------
if menu == "🏠 Home":
    st.title("🎓 Student Attendance Management System")
    st.markdown("""
        This system helps manage and analyze student attendance efficiently.  
        Use the sidebar to:
        - ➕ Add new students  
        - 🗓️ Mark attendance  
        - 📋 View records  
        - 📊 Analyze attendance patterns  
        - 📈 Generate reports
    """)
    st.image("https://cdn-icons-png.flaticon.com/512/3135/3135755.png", width=200)

# -----------------------------------
# ADD STUDENT
# -----------------------------------
elif menu == "➕ Add Student":
    st.subheader("➕ Register New Student")

    with st.form("add_student_form"):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            student_id = st.text_input("Student ID (e.g. AK22/PHS/CSC/001)")
        with col2:
            name = st.text_input("Full Name")
        with col3:
            department = st.text_input("Department")
        with col4:
            level = st.selectbox("Level", ["100", "200", "300", "400", "500"])
        
        submitted = st.form_submit_button("Add Student")

        if submitted:
            if student_id and name:
                add_student(student_id, name, department, level)
                st.success(f"✅ Student '{name}' added successfully!")
            else:
                st.error("Please fill all required fields.")

    st.subheader("Registered Students")
    students = get_students()
    if students:
        st.dataframe(pd.DataFrame(students, columns=["Student ID", "Name", "Department", "Level"]), use_container_width=True)
    else:
        st.info("No students registered yet.")

# -----------------------------------
# MARK ATTENDANCE
# -----------------------------------
elif menu == "🗓️ Mark Attendance":
    st.subheader("🗓️ Mark Attendance")

    students = get_students()
    if not students:
        st.warning("⚠️ No students found. Please add students first.")
    else:
        df_students = pd.DataFrame(students, columns=["Student ID", "Name", "Department", "Level"])
        course = st.text_input("Enter Course Code (e.g. CSC301)")
        date = st.date_input("Select Date", datetime.today())

        if course:
            st.write("### Mark Attendance:")
            attendance_data = []
            for index, row in df_students.iterrows():
                status = st.radio(
                    f"{row['Name']} ({row['Student ID']})",
                    ["Present", "Absent"],
                    horizontal=True,
                    key=row['Student ID']
                )
                attendance_data.append((row['Student ID'], course, date.strftime("%Y-%m-%d"), status))

            if st.button("✅ Save Attendance"):
                for record in attendance_data:
                    mark_attendance(*record)
                st.success("Attendance recorded successfully!")

# -----------------------------------
# VIEW RECORDS
# -----------------------------------
elif menu == "📋 View Records":
    st.subheader("📋 View Attendance Records")
    df = get_attendance()
    if df.empty:
        st.info("No attendance records yet.")
    else:
        dept = st.selectbox("Filter by Department", ["All"] + sorted(df["department"].unique().tolist()))
        course = st.selectbox("Filter by Course", ["All"] + sorted(df["course"].unique().tolist()))
        
        if dept != "All":
            df = df[df["department"] == dept]
        if course != "All":
            df = df[df["course"] == course]

        st.dataframe(df, use_container_width=True)
        st.success(f"Showing {len(df)} attendance records.")

# -----------------------------------
# ANALYTICS DASHBOARD
# -----------------------------------
elif menu == "📊 Analytics Dashboard":
    st.subheader("📊 Attendance Insights")
    df = get_attendance()
    if df.empty:
        st.info("No attendance data yet.")
    else:
        total = len(df)
        present = len(df[df["status"] == "Present"])
        attendance_rate = round((present / total) * 100, 2)
        st.metric("Overall Attendance Rate", f"{attendance_rate}%")

        # Chart: Attendance per student
        student_summary = (
            df.groupby(["student_id", "name"])["status"]
            .apply(lambda x: (x == "Present").mean() * 100)
            .reset_index(name="Attendance %")
        )
        fig1 = px.bar(student_summary, x="name", y="Attendance %", color="Attendance %", title="Student Attendance Percentage")
        st.plotly_chart(fig1, use_container_width=True)

        # Chart: Daily trend
        daily_summary = (
            df.groupby("date")["status"]
            .apply(lambda x: (x == "Present").mean() * 100)
            .reset_index(name="Daily Attendance %")
        )
        fig2 = px.line(daily_summary, x="date", y="Daily Attendance %", markers=True, title="Daily Attendance Trend")
        st.plotly_chart(fig2, use_container_width=True)

# -----------------------------------
# REPORTS
# -----------------------------------
elif menu == "📈 Reports":
    st.subheader("📈 Attendance Reports")
    df = get_attendance()
    if df.empty:
        st.info("No attendance data available.")
    else:
        report_df = (
            df.groupby(["student_id", "name", "department", "level"])["status"]
            .apply(lambda x: (x == "Present").mean() * 100)
            .reset_index(name="Attendance %")
        )

        threshold = st.slider("Select attendance threshold (%)", 50, 100, 75)
        low_attendance = report_df[report_df["Attendance %"] < threshold]

        st.warning(f"⚠️ {len(low_attendance)} students below {threshold}% attendance.")
        st.dataframe(low_attendance, use_container_width=True)

        csv = report_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download Attendance Report (CSV)",
            data=csv,
            file_name=f"attendance_report_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )
