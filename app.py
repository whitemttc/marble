import streamlit as st
from supabase import create_client, Client
import pandas as pd
import time

# 1. 수파베이스 연결
url = st.secrets["SUPABASE_URL"]
key = st.secrets["SUPABASE_KEY"]
supabase: Client = create_client(url, key)

st.set_page_config(page_title="구슬 은행 관리자", page_icon="🏦", layout="wide")
st.title("🏦 구슬 통장 관리자 (교사용)")

# 2. 학생 목록 가져오기
# 캐시를 사용하지 않거나, 캐시 무효화를 적극적으로 하여 실시간 반영
def get_students():
    res = supabase.table("marble_students").select("*").order("name").execute()
    return res.data

# st.cache_data를 제거하여 항상 최신 데이터를 불러오도록 수정
students = get_students()

if not students:
    st.warning("Supabase에 등록된 학생이 없습니다. 먼저 학생 데이터를 추가해주세요.")
    st.stop()

# 3. 전체 학생 현황 보여주기
st.subheader("📊 전체 학생 현황")
df_students = pd.DataFrame(students)
st.dataframe(df_students[['name', 'white_balance', 'red_balance', 'unique_code']], use_container_width=True)

# 4. 구슬 지급/차감 폼
st.divider()
st.subheader("📝 구슬 지급 및 차감")

col1, col2 = st.columns(2)
with col1:
    # 학생 선택
    student_dict = {s['name']: s for s in students}
    selected_name = st.selectbox("학생 선택", list(student_dict.keys()))
    selected_student = student_dict[selected_name]

    # 구슬 종류 선택
    marble_type = st.radio("구슬 색상", ["하얀색 ⚪", "빨간색 🔴"])
    marble_db_val = "하얀색" if "하얀색" in marble_type else "빨간색"
    
with col2:
    amount = st.number_input("증감 개수 (+는 지급, -는 차감)", value=1, step=1)
    reason = st.text_input("내용 (예: 우수 질문, 지각 등)")

# 처리 결과 메시지를 보여줄 빈 공간 (상단에 띄우기 위함)
msg_placeholder = st.empty()

if st.button("적용하기", type="primary"):
    if not reason:
        st.error("내용을 입력해주세요.")
    else:
        new_white = selected_student['white_balance']
        new_red = selected_student['red_balance']
        
        if marble_db_val == "하얀색":
            new_white += amount
        else:
            new_red += amount

        # 잔고 업데이트
        supabase.table("marble_students").update({
            "white_balance": new_white,
            "red_balance": new_red
        }).eq("id", selected_student['id']).execute()

        # 내역 추가
        supabase.table("marble_transactions").insert({
            "student_id": selected_student['id'],
            "marble_type": marble_db_val,
            "amount": amount,
            "reason": reason
        }).execute()

        # 명확한 완료 메시지
        action_word = "지급" if amount > 0 else "차감"
        msg_placeholder.success(f"✅ {selected_name} 학생에게 {marble_db_val} 구슬 {abs(amount)}개 {action_word} 완료되었습니다!")
        
        # 메시지를 잠깐 보여주고 화면을 즉시 새로고침하여 표를 갱신
        time.sleep(1.5)
        st.rerun()
