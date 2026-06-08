import streamlit as st
import pandas as pd
import psycopg2
from datetime import datetime
import plotly.express as px
import io
import os
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ====================== НАСТРОЙКИ СТРАНИЦЫ И CSS ======================
st.set_page_config(page_title="Chip-Master", layout="wide")
st.markdown("""
    <style>
        section.main { background-color: #f8f9fa !important; }
        .stButton > button { background-color: #00BFA5 !important; color: white !important; border-radius: 6px; }
        .stButton > button:hover { background-color: #009688 !important; }
        [data-testid="stSidebarNav"] [role="radio"][aria-checked="true"] > div > div {
            background-color: #00BFA5 !important;
        }
    </style>
""", unsafe_allow_html=True)

# ====================== ПОДКЛЮЧЕНИЕ К БД ======================
DB_HOST = "localhost"
DB_NAME = "chip-master"
DB_USER = "postgres"
DB_PASS = "123"

def get_db_connection():
    return psycopg2.connect(host=DB_HOST, database=DB_NAME, user=DB_USER, password=DB_PASS)

def run_query(query, params=None):
    conn = get_db_connection()
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df

def execute_query(query, params=None):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(query, params)
    conn.commit()
    cur.close()
    conn.close()

# ====================== ПОДДЕРЖКА КИРИЛЛИЦЫ В PDF ======================
font_path = None
possible_fonts = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",          
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",          
    "C:/Windows/Fonts/arial.ttf",                                
    "/System/Library/Fonts/Supplemental/Arial.ttf"              
]
for path in possible_fonts:
    if os.path.exists(path):
        font_path = path
        break
if font_path:
    pdfmetrics.registerFont(TTFont("Arial", font_path))

# ====================== АВТОРИЗАЦИЯ ======================
if 'user_role' not in st.session_state:
    st.session_state.user_role = None
    st.session_state.username = None
    st.session_state.client_id = None

def login_page():
    st.title("Информационная система Chip-Master")
    
    tab1, tab2 = st.tabs(["Личный кабинет сотрудника", "Портал для клиентов"])
    
    with tab1:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.subheader("Вход для сотрудников")
            with st.form("employee_login_form"):
                emp_login = st.text_input("Логин сотрудника") 
                emp_password = st.text_input("Пароль", type="password")
                emp_submitted = st.form_submit_button("Войти в систему")
                
                if emp_submitted:
                    if emp_login and emp_password:
                        login_clean = emp_login.strip()
                        password_clean = emp_password.strip()
                        
                        if login_clean == "admin" and password_clean == "123":
                            st.session_state.user_role = "Директор"
                            st.session_state.username = "Главный Директор"
                            st.success("Успешный вход под мастер-аккаунтом Директора!")
                            st.rerun()
                        
                        # Если введены другие данные, проверяем обычную базу данных
                        emp_res = run_query("""
                            SELECT employee_fullname, employee_position 
                            FROM employee 
                            WHERE employee_login = %s AND employee_password = %s
                        """, (login_clean, password_clean))
                        
                        if not emp_res.empty:
                            db_fullname = emp_res.iloc[0]['employee_fullname']
                            db_position = emp_res.iloc[0]['employee_position']
                            
                            position_lower = db_position.lower()
                            if "администратор" in position_lower or "админ" in position_lower:
                                mapped_role = "Администратор"
                            elif "директор" in position_lower:
                                mapped_role = "Директор"
                            elif "менеджер" in position_lower:
                                mapped_role = "Менеджер склада"
                            elif "мастер" in position_lower or "диагност" in position_lower or "инженер" in position_lower:
                                mapped_role = "Инженер"
                            else:
                                mapped_role = "Инженер"
                                
                            st.session_state.user_role = mapped_role
                            st.session_state.username = db_fullname 
                            st.success(f"Успешный вход! Должность в БД: {db_position}")
                            st.rerun()
                        else:
                            st.error("❌ Неверный логин или пароль сотрудника.")
                    else:
                        st.error("Пожалуйста, заполните оба поля (Логин и Пароль).")
                        
    with tab2:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Быстрая проверка по номеру")
            with st.form("quick_search_form"):
                order_num = st.number_input("Введите номер заказ-наряда", min_value=1, step=1)
                search_submitted = st.form_submit_button("Узнать статус")
                if search_submitted:
                    res = run_query("""
                        SELECT wo.work_order_id, d.device_brand || ' ' || d.device_model AS device,
                               wo.work_order_status, wo.work_order_appointment_data, wo.work_order_planned_date,
                               wo.work_order_price::numeric AS price_num
                        FROM work_order wo
                        LEFT JOIN device d ON wo.device_id = d.device_id
                        WHERE wo.work_order_id = %s
                    """, (int(order_num),))
                    
                    if not res.empty:
                        st.success(f"Заказ-наряд №{res.iloc[0]['work_order_id']}")
                        
                        status = res.iloc[0]['work_order_status']
                        if status in ['Готов к выдаче', 'Завершён']:
                            st.success(f"**Текущий статус:** {status}")
                        elif status in ['Принят', 'Утверждён', 'Продиагностирован']:
                            st.info(f"**Текущий статус:** {status}")
                        else:
                            st.warning(f"**Текущий статус:** {status}")
                            
                        st.markdown(f"""
                        * **Устройство:** {res.iloc[0]['device']}
                        * **Дата приема:** {res.iloc[0]['work_order_appointment_data']}
                        * **Плановая выдача:** {res.iloc[0]['work_order_planned_date']}
                        """)
                        price = res.iloc[0]['price_num']
                        st.write(f"**Стоимость:** {price:,.0f} ₽" if pd.notnull(price) else "**Стоимость:** На этапе диагностики")
                    else:
                        st.error("Заказ-наряд с таким номером не найден в системе.")
                        
        with col2:
            st.subheader("Вход в Личный кабинет")
            with st.form("client_login_form"):
                client_phone = st.text_input("Введите номер телефона (указанный при сдаче)")
                client_submitted = st.form_submit_button("Войти в ЛК клиента")
                if client_submitted:
                    if client_phone:
                        c_res = run_query("SELECT client_id, client_fullname FROM client WHERE client_number = %s", (client_phone.strip(),))
                        if not c_res.empty:
                            st.session_state.user_role = "Клиент"
                            st.session_state.username = c_res.iloc[0]['client_fullname']
                            st.session_state.client_id = int(c_res.iloc[0]['client_id'])
                            st.rerun()
                        else:
                            st.error("Клиент с таким номером телефона не зарегистрирован.")
                    else:
                        st.error("Пожалуйста, заполните поле номера телефона.")

if st.session_state.user_role is None:
    login_page()
    st.stop()

role = st.session_state.user_role
st.sidebar.success(f"{st.session_state.username} ({role})")
if st.sidebar.button("Выйти"):
    st.session_state.user_role = None
    st.session_state.username = None
    st.session_state.client_id = None
    st.rerun()

can_edit = role not in ["Директор", "Клиент"]

# ====================== МЕНЮ (МАРШРУТИЗАЦИЯ ПО РОЛЯМ) ======================
menu_options = []
if role == "Администратор":
    menu_options = ["Клиенты", "Устройства", "Заказ-наряды", "Отчёты"]
elif role == "Инженер":
    menu_options = ["Заказ-наряды"]
elif role == "Менеджер склада":
    menu_options = ["Склад запчастей", "Заказы поставщикам"]
else:
    menu_options = ["Клиенты", "Устройства", "Заказ-наряды", "Склад запчастей", "Заказы поставщикам", "Отчёты", "Добавить сотрудника"]

menu = st.sidebar.radio("Меню навигации", menu_options)

def render_pagination(df, page_key, per_page=10):
    total_pages = max(1, (len(df) - 1) // per_page + 1)
    page = st.number_input("Страница", min_value=1, max_value=total_pages, value=1, step=1, key=page_key)
    start = (page - 1) * per_page
    end = start + per_page
    return df.iloc[start:end]

# ====================== 1. КЛИЕНТЫ ======================
if menu == "Клиенты":
    st.title("Управление клиентами")
    clients_df = run_query("""
        SELECT client_id, client_fullname AS "ФИО клиента", 
               client_number AS "Телефон", client_mail AS "Email"
        FROM client ORDER BY client_fullname
    """)
    search = st.text_input("Поиск по ФИО", key="client_search")
    display_df = clients_df.copy()
    if search:
        display_df = display_df[display_df["ФИО клиента"].str.contains(search, case=False, na=False)]
    display_df.insert(0, "№ п/п", range(1, len(display_df) + 1))
    paginated_df = render_pagination(display_df, "client_page")
    st.dataframe(paginated_df[["№ п/п", "ФИО клиента", "Телефон", "Email"]], use_container_width=True, hide_index=True)

    if can_edit and role == "Администратор":
        col1, col2 = st.columns(2)
        with col1:
            with st.expander("Добавить нового клиента"):
                with st.form("add_client"):
                    fullname = st.text_input("ФИО")
                    phone = st.text_input("Телефон")
                    email = st.text_input("Email")
                    if st.form_submit_button("Добавить"):
                        execute_query("INSERT INTO client(client_fullname, client_number, client_mail) VALUES (%s,%s,%s)", (fullname, phone, email))
                        st.success("Клиент добавлен!")
                        st.rerun()
        with col2:
            with st.expander("Редактировать клиента"):
                client_dict = {row["ФИО клиента"]: row["client_id"] for _, row in clients_df.iterrows()}
                selected_client_name = st.selectbox("Выберите клиента", options=list(client_dict.keys()))
                if selected_client_name:
                    selected_id = client_dict[selected_client_name]
                    client_data = clients_df[clients_df['client_id'] == selected_id].iloc[0]
                    with st.form("edit_client"):
                        new_fullname = st.text_input("ФИО", value=client_data["ФИО клиента"])
                        new_phone = st.text_input("Телефон", value=client_data["Телефон"] or "")
                        new_email = st.text_input("Email", value=client_data["Email"] or "")
                        if st.form_submit_button("Сохранить"):
                            execute_query("UPDATE client SET client_fullname=%s, client_number=%s, client_mail=%s WHERE client_id=%s", (new_fullname, new_phone, new_email, selected_id))
                            st.success("Данные обновлены!")
                            st.rerun()

# ====================== 2. УСТРОЙСТВА ======================
elif menu == "Устройства":
    st.title("Управление устройствами")
    devices_df = run_query("""
        SELECT device_id, device_type AS "Тип", device_brand AS "Бренд",
               device_model AS "Модель", device_serial AS "Серийный номер"
        FROM device ORDER BY device_brand, device_model
    """)
    search = st.text_input("Поиск по бренду", key="device_search")
    display_df = devices_df.copy()
    if search:
        display_df = display_df[display_df["Бренд"].str.contains(search, case=False, na=False)]
    display_df.insert(0, "№ п/п", range(1, len(display_df) + 1))
    paginated_df = render_pagination(display_df, "device_page")
    st.dataframe(paginated_df[["№ п/п", "Тип", "Бренд", "Модель", "Серийный номер"]], use_container_width=True, hide_index=True)

    if can_edit and role == "Администратор":
        col1, col2 = st.columns(2)
        with col1:
            with st.expander("Добавить устройство"):
                with st.form("add_device"):
                    dtype = st.text_input("Тип")
                    brand = st.text_input("Бренд")
                    model = st.text_input("Модель")
                    serial = st.text_input("Серийный номер")
                    if st.form_submit_button("Добавить"):
                        execute_query("INSERT INTO device(device_type, device_brand, device_model, device_serial) VALUES (%s,%s,%s,%s)", (dtype, brand, model, serial))
                        st.success("Устройство добавлено!")
                        st.rerun()
        with col2:
            with st.expander("Редактировать устройство / Исправить опечатку"):
                if not devices_df.empty:
                    # Создаем словарь для выбора устройства по его бренду, модели и серийнику
                    device_dict = {f"{row['Бренд']} {row['Модель']} (S/N: {row['Серийный номер']})": row["device_id"] for _, row in devices_df.iterrows()}
                    selected_device_name = st.selectbox("Выберите устройство для исправления:", options=list(device_dict.keys()))
                    
                    if selected_device_name:
                        selected_d_id = device_dict[selected_device_name]
                        dev_data = devices_df[devices_df['device_id'] == selected_d_id].iloc[0]
                        
                        with st.form("edit_device_form"):
                            new_type = st.text_input("Тип", value=dev_data["Тип"])
                            new_brand = st.text_input("Бренд", value=dev_data["Бренд"])
                            new_model = st.text_input("Модель", value=dev_data["Модель"])
                            new_serial = st.text_input("Серийный номер", value=dev_data["Серийный номер"] or "")
                            
                            if st.form_submit_button("Сохранить изменения"):
                                execute_query("""
                                    UPDATE device 
                                    SET device_type=%s, device_brand=%s, device_model=%s, device_serial=%s 
                                    WHERE device_id=%s
                                """, (new_type, new_brand, new_model, new_serial, selected_d_id))
                                st.success("Данные устройства успешно обновлены!")
                                st.rerun()
                else:
                    st.info("В базе данных еще нет устройств.")

# ====================== 3. ЗАКАЗ-НАРЯДЫ ======================
elif menu == "Заказ-наряды":
    st.title("Журнал заказ-нарядов")
    orders_df = run_query("""
        SELECT wo.work_order_id, c.client_fullname AS "Клиент",
               d.device_brand || ' ' || d.device_model AS "Устройство",
               wo.employee_fullname AS "Сотрудник",
               wo.work_order_appointment_data AS "Дата приёма",
               wo.work_order_planned_date AS "План. выдача",
               wo.work_order_status AS "Статус",
               wo.work_order_description AS "Описание неисправности",
               wo.work_order_diagnostic_result AS "Результат диагностики",
               wo.work_order_price::numeric AS price_num
        FROM work_order wo
        LEFT JOIN client c ON wo.client_id = c.client_id
        LEFT JOIN device d ON wo.device_id = d.device_id
        ORDER BY wo.work_order_appointment_data DESC
    """)
    
    display_df = orders_df.copy()
    display_df.insert(0, "Заказ №", display_df["work_order_id"])
    
    # Безопасное приведение к числу для корректного форматирования строки
    if "price_num" in display_df.columns:
        display_df["price_num"] = pd.to_numeric(display_df["price_num"], errors="coerce")
    
    display_df["Стоимость, ₽"] = display_df["price_num"].apply(
        lambda x: f"{x:,.0f} ₽" if pd.notnull(x) else "Не оценено"
    )

    cols_to_show = ["Заказ №", "Клиент", "Устройство", "Сотрудник", "Дата приёма", "План. выдача", "Статус", "Описание неисправности", "Результат диагностики", "Стоимость, ₽"]
    
    status_filter = st.selectbox("Фильтр по статусу", ["Все"] + sorted(display_df["Статус"].dropna().unique().tolist()))
    if status_filter != "Все":
        display_df = display_df[display_df["Статус"] == status_filter]

    paginated_df = render_pagination(display_df, "order_page", per_page=8)
    st.dataframe(paginated_df[cols_to_show], use_container_width=True, hide_index=True)

    if role == "Администратор":
        # --- МЕНЮ ОФОРМЛЕНИЯ НОВОГО ЗАКАЗА ---
        with st.expander("Оформить новый заказ-наряд"):
            clients = run_query("SELECT client_id, client_fullname FROM client ORDER BY client_fullname")
            devices = run_query("SELECT device_id, device_brand || ' ' || device_model AS name FROM device")
            
            employees = run_query("""
                SELECT employee_fullname, employee_position FROM employee
                WHERE lower(employee_position) LIKE '%мастер%' 
                   OR lower(employee_position) LIKE '%инженер%'
                   OR lower(employee_position) LIKE '%диагност%'
            """)
            
            with st.form("new_order_form"):
                client_dict = {row['client_fullname']: row['client_id'] for _, row in clients.iterrows()}
                device_dict = {row['name']: row['device_id'] for _, row in devices.iterrows()}
                emp_dict = {f"{row['employee_fullname']} ({row['employee_position']})": row['employee_fullname'] for _, row in employees.iterrows()}
                
                sel_client = st.selectbox("Клиент", options=list(client_dict.keys()))
                sel_device = st.selectbox("Устройство", options=list(device_dict.keys()))
                
                # Защита от падения Streamlit, если список мастеров пуст
                if not emp_dict:
                    st.error("В БД нет доступных мастеров/инженеров. Проверьте таблицу employee.")
                    sel_emp_display = None
                else:
                    sel_emp_display = st.selectbox("Назначить сотрудника на ремонт", options=list(emp_dict.keys()))
                
                col1, col2 = st.columns(2)
                app_date = col1.date_input("Дата приёма", datetime.today())
                plan_date = col2.date_input("Плановая дата выдачи", datetime.today())
                desc = st.text_area("Описание неисправности")
                
                if st.form_submit_button("Создать заказ"):
                    if not sel_emp_display:
                        st.error("Невозможно создать заказ-наряд без назначения мастера!")
                    else:
                        actual_emp_name = emp_dict[sel_emp_display]
                        execute_query("""
                            INSERT INTO work_order (device_id, client_id, employee_fullname, work_order_appointment_data, work_order_planned_date, work_order_status, work_order_description)
                            VALUES (%s, %s, %s, %s, %s, 'Принят', %s)
                        """, (device_dict[sel_device], client_dict[sel_client], actual_emp_name, app_date, plan_date, desc))
                        st.success(f"Заказ-наряд зарегистрирован на сотрудника: {actual_emp_name}!")
                        st.rerun()

            # --- МЕНЮ ИЗМЕНЕНИЯ СТАТУСА И ПЕРЕНАЗНАЧЕНИЯ МАСТЕРА ---
        with st.expander("Изменить статус и мастера заказа"):
            all_orders = run_query("SELECT work_order_id, work_order_status, employee_fullname FROM work_order ORDER BY work_order_id DESC")
                
            if not all_orders.empty: 
                order_options = {
                    f"Заказ №{row['work_order_id']} (Текущий статус: {row['work_order_status']})": row 
                    for _, row in all_orders.iterrows()
                }
                selected_order_str = st.selectbox("Выберите заказ для редактирования:", list(order_options.keys()))
                    
                selected_order_data = order_options[selected_order_str]
                selected_order_id = int(selected_order_data['work_order_id'])
                current_status = selected_order_data['work_order_status']
                current_master = selected_order_data['employee_fullname']
                    
                employees_edit = run_query("""
                    SELECT employee_fullname, employee_position FROM employee
                    WHERE lower(employee_position) LIKE '%мастер%' 
                       OR lower(employee_position) LIKE '%инженер%'
                       OR lower(employee_position) LIKE '%диагност%'
                """)
                emp_list = employees_edit['employee_fullname'].tolist() if not employees_edit.empty else []
                    
                status_list = ["Принят", "Утверждён", "Ожидает деталь", "Готов к выдаче", "Завершён"]
                    
                try:
                    default_status_idx = status_list.index(current_status)
                except ValueError:
                    default_status_idx = 0
                        
                try:
                    default_emp_idx = emp_list.index(current_master) if current_master in emp_list else 0
                except ValueError:
                    default_emp_idx = 0
                with st.form("admin_order_edit_form"):
                    new_status = st.selectbox("Укажите новый статус:", status_list, index=default_status_idx)
                    
                    if emp_list:
                        new_master = st.selectbox("Назначить/Переназначить мастера:", emp_list, index=default_emp_idx)
                    else:
                        st.warning("В БД нет доступных мастеров. Мастер останется прежним.")
                        new_master = current_master
                    
                    if st.form_submit_button("Сохранить изменения"):
                        execute_query("""
                            UPDATE work_order 
                            SET work_order_status = %s, employee_fullname = %s 
                            WHERE work_order_id = %s
                        """, (new_status, new_master, selected_order_id))
                            
                        st.success(f"Заказ №{selected_order_id} успешно обновлен! Статус: «{new_status}», Мастер: {new_master}")
                        st.rerun()
            else:
                st.info("В базе пока нет ни одного заказа.")

    if role == "Инженер":
        st.subheader("Рабочее место мастера")
        with st.expander("Внести результаты диагностики / Завершить ремонт"):
            order_dict = {f"Заказ №{row['work_order_id']} — {row['Устройство']}": row['work_order_id'] for _, row in orders_df.iterrows()}
            sel_order_str = st.selectbox("Выберите заказ", options=list(order_dict.keys()))
            if sel_order_str:
                sel_order_id = order_dict[sel_order_str]
                with st.form("diag_form"):
                    diag_res = st.text_area("Результат диагностики")
                    price = st.number_input("Стоимость ремонта (руб)", min_value=0, step=500)
                    new_status = st.selectbox("Изменить статус", ["Продиагностирован",  "Ожидает деталь", "Готов к выдаче"])
                    if st.form_submit_button("Сохранить"):
                        execute_query("""
                            UPDATE work_order SET work_order_diagnostic_result = %s, work_order_price = %s, work_order_status = %s WHERE work_order_id = %s
                        """, (diag_res, price, new_status, sel_order_id))
                        st.success("Данные обновлены!")
                        st.rerun()

        with st.expander("Запросить запчасти со склада под ремонт"):
            parts = run_query("SELECT part_article, part_name || ' (Доступно: ' || part_number || ' шт.)' AS name, part_number FROM part")
            order_dict = {f"Заказ №{row['work_order_id']} — {row['Устройство']}": row['work_order_id'] for _, row in orders_df.iterrows()}
            
            with st.form("warehouse_req_form"):
                sel_order_str = st.selectbox("Для какого заказ-наряда", options=list(order_dict.keys()))
                part_dict = {row['name']: (row['part_article'], row['part_number']) for _, row in parts.iterrows()}
                sel_part_str = st.selectbox("Запчасть", options=list(part_dict.keys()))
                qty = st.number_input("Необходимое количество (шт)", min_value=1, step=1)
                
                if st.form_submit_button("Получить и списать со склада"):
                    actual_order_id = order_dict[sel_order_str]
                    part_article, part_stock = part_dict[sel_part_str]
                    
                    if part_stock < qty:
                        st.error(f"Недостаточно деталей на складе! Доступно всего: {part_stock} шт. Обратитесь к менеджеру склада для оформления заказа у поставщика.")
                    else:
                        try:
                            conn = get_db_connection()
                            cur = conn.cursor()
                            cur.execute("UPDATE part SET part_number = part_number - %s WHERE part_article = %s", (qty, part_article))
                            cur.execute("""
                                INSERT INTO requires (work_order_id, part_article) 
                                VALUES (%s, %s) ON CONFLICT DO NOTHING
                            """, (actual_order_id, part_article))
                            conn.commit()
                            cur.close()
                            conn.close()
                            st.success("Запчасти успешно выданы со склада и привязаны к заказу!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Ошибка при выдаче детали: {e}")

# ====================== 4. СКЛАД ЗАПЧАСТЕЙ ======================
elif menu == "Склад запчастей":
    st.title("Номенклатура и остатки")
    parts_df = run_query("""
        SELECT part_article AS "Артикул", part_name AS "Наименование", 
               part_price AS "Цена покупки (руб)", part_sell AS "Цена продажи (руб)", 
               part_number AS "Остаток на складе"
        FROM part ORDER BY part_name
    """)
    st.dataframe(parts_df, use_container_width=True, hide_index=True)

    if role == "Менеджер склада":
        with st.expander("Изменить количество запчасти в наличии вручную"):
            with st.form("edit_part_qty_form"):
                part_map = {row["Наименование"]: row["Артикул"] for _, row in parts_df.iterrows()}
                selected_part_name = st.selectbox("Выберите деталь", options=list(part_map.keys()))
                current_qty = parts_df[parts_df["Наименование"] == selected_part_name]["Остаток на складе"].values[0]
                new_qty = st.number_input("Установить новое количество", min_value=0, value=int(current_qty), step=1)
                if st.form_submit_button("Обновить остаток"):
                    execute_query("UPDATE part SET part_number = %s WHERE part_article = %s", (new_qty, part_map[selected_part_name]))
                    st.success("Количество на складе успешно изменено!")
                    st.rerun()

# ====================== 4.1 ЗАКАЗЫ ПОСТАВЩИКАМ ======================
elif menu == "Заказы поставщикам":
    st.title("Управление заказами поставщиков")
    
    sup_orders_df = run_query("""
        SELECT o.ord_number AS "Номер заказа", 
               COALESCE(p2.supplier_name, 'Не указан') AS "Поставщик", 
               o.ord_summ AS "Сумма заказа", 
               CASE WHEN o.ord_status THEN 'Доставлен' ELSE 'В ожидании' END AS "Статус",
               o.ord_status
        FROM ord o
        LEFT JOIN performs2 p2 ON o.ord_number = p2.ord_number
        ORDER BY o.ord_number DESC
    """)
    
    st.dataframe(sup_orders_df.drop(columns=['ord_status']), use_container_width=True, hide_index=True)

    if role == "Менеджер склада":
        with st.expander("Заказать отсутствующие запчасти у поставщика (Вызов процедуры)"):
            parts = run_query("SELECT part_article, part_name FROM part")
            suppliers = run_query("SELECT supplier_name FROM supplier")
            active_orders = run_query("SELECT work_order_id, work_order_status FROM work_order WHERE work_order_status NOT IN ('Завершён', 'Завершен','Выдан клиенту')")
            
            with st.form("supplier_order_proc_form"):
                part_dict = {row['part_name']: row['part_article'] for _, row in parts.iterrows()}
                sel_part_str = st.selectbox("Какую деталь заказать", options=list(part_dict.keys()))
                sel_supplier = st.selectbox("Выберите поставщика", options=suppliers['supplier_name'].tolist())
                qty = st.number_input("Количество для заказа", min_value=1, step=1)
                
                order_options = ["Нет (заказ для пополнения склада)"] + [f"Заказ №{row['work_order_id']} (Статус: {row['work_order_status']})" for _, row in active_orders.iterrows()]
                sel_order_opt = st.selectbox("Заказ под конкретный ремонт инженера?", options=order_options)
                
                if st.form_submit_button("Запустить процедуру create_supplier_order"):
                    p_work_order_id = None
                    if sel_order_opt != "Нет (заказ для пополнения склада)":
                        p_work_order_id = int(sel_order_opt.split(" №")[1].split(" ")[0])
                    
                    try:
                        execute_query("CALL create_supplier_order(%s, %s, %s, %s, %s)", 
                                      (st.session_state.username, part_dict[sel_part_str], sel_supplier, qty, p_work_order_id))
                        st.success("Хранимая процедура успешно выполнена! Заказ поставщику зарегистрирован.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Ошибка вызова хранимой процедуры: {e}")

        with st.expander("Принять заказ (отметить как Доставлен)"):
            pending_orders = sup_orders_df[sup_orders_df['ord_status'] == False]
            if pending_orders.empty:
                st.info("Нет заказов, ожидающих доставки.")
            else:
                with st.form("receive_order_form"):
                    sel_ord_num = st.selectbox("Выберите Номер заказа для приемки", options=pending_orders["Номер заказа"].tolist())
                    if st.form_submit_button("Подтвердить получение и пополнить склад"):
                        try:
                            col_info = run_query("""
                                SELECT column_name FROM information_schema.columns 
                                WHERE table_name = 'contains' AND column_name IN ('quantity', 'amount', 'count', 'part_number', 'contains_number')
                            """)
                            qty_column = col_info['column_name'].values[0] if not col_info.empty else 'contains_number'
                            
                            conn = get_db_connection()
                            cur = conn.cursor()
                            cur.execute("UPDATE ord SET ord_status = TRUE WHERE ord_number = %s", (sel_ord_num,))
                            cur.execute(f"""
                                UPDATE part p
                                SET part_number = p.part_number + c.{qty_column}::int
                                FROM contains c
                                WHERE c.part_article = p.part_article AND c.ord_number = %s
                            """, (sel_ord_num,))
                            conn.commit()
                            cur.close()
                            conn.close()
                            st.success("Заказ принят! Запчасти успешно оприходованы на склад.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Ошибка при приемке заказа: {e}")

# ====================== 5. ОТЧЁТЫ ======================
elif menu == "Отчёты":
    st.title("Аналитические отчёты")
    

    user_role = st.session_state.get("user_role", "").lower()

    available_reports = ["Отчет №1: Выполненные работы и доходы за период"]
    
    if "директор" in user_role:
        available_reports.extend([
            "Отчет №2: Отчет о загрузке инженеров",
            "Отчет №3: Анализ оборачиваемости запчастей"
        ])


    report_type = st.selectbox("Выберите отчёт для формирования", available_reports)


    # --- ОТЧЕТ 1 (Доступен и Директору, и Администратору) ---
    if report_type == "Отчет №1: Выполненные работы и доходы за период":
        st.subheader("Финансовые показатели центра")
        col1, col2 = st.columns(2)
        start_date = col1.date_input("Начало периода", datetime(2023, 10, 1))
        end_date = col2.date_input("Конец периода", datetime.today())

        if st.button("Сгенерировать Отчёт №1"):
            report1_df = run_query("""
                SELECT 
                    TO_CHAR(wo.work_order_planned_date, 'YYYY-MM') AS "Месяц и год",
                    COUNT(DISTINCT wo.work_order_id) AS "Кол-во заказов",
                    COALESCE(SUM(wo.work_order_price::numeric), 0) AS "Стоимость работ, руб.",
                    COALESCE(SUM(p.part_sell::numeric), 0) AS "Стоимость запчастей, руб."
                FROM work_order wo
                LEFT JOIN requires r ON wo.work_order_id = r.work_order_id
                LEFT JOIN part p ON r.part_article = p.part_article
                WHERE wo.work_order_planned_date BETWEEN %s AND %s
                GROUP BY TO_CHAR(wo.work_order_planned_date, 'YYYY-MM')
                ORDER BY "Месяц и год"
            """, (start_date, end_date))

            if not report1_df.empty:
                report1_df["Общий доход, руб."] = report1_df["Стоимость работ, руб."] + report1_df["Стоимость запчастей, руб."]
                
                # Форматирование для вывода в UI
                display_rep1 = report1_df.copy()
                for col in ["Стоимость работ, руб.", "Стоимость запчастей, руб.", "Общий доход, руб."]:
                    display_rep1[col] = display_rep1[col].apply(lambda x: f"{x:,.0f} ₽")
                
                st.dataframe(display_rep1, use_container_width=True, hide_index=True)

                # Генерация PDF
                buffer = io.BytesIO()
                doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=30)
                elements = []
                styles = getSampleStyleSheet()
                
                title_style = styles['Title']
                if font_path:
                    title_style.fontName = "Arial"
                elements.append(Paragraph("Отчет о выполненных работах и доходах", title_style))
                elements.append(Spacer(1, 20))

                table_data = [report1_df.columns.tolist()]
                for _, row in display_rep1.iterrows():
                    table_data.append(row.tolist())

                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ]))
                if font_path:
                    table.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), "Arial")]))
                elements.append(table)
                
                doc.build(elements)
                buffer.seek(0)
                
                st.download_button("Экспорт в PDF", data=buffer, file_name="report_1.pdf", mime="application/pdf")
            else:
                st.warning("Нет данных за выбранный период.")


    # --- ОТЧЕТ 2 (Строго для Директора) ---
    elif report_type == "Отчет №2: Отчет о загрузке инженеров":
        # Двойная защитная проверка роли на бэкенде
        if "директор" not in user_role:
            st.error("Ошибка доступа! Просмотр этого отчета доступен только Директору.")
        else:
            st.subheader("Оценка производительности рабочей нагрузки")
            if st.button("Сгенерировать Отчёт №2"):
                report2_df = run_query("""
                    SELECT 
                        e.employee_fullname AS "Сотрудник", 
                        e.employee_position AS "Должность",
                        COUNT(wo.work_order_id) AS "Кол-во завершённых заказов",
                        ROUND(AVG(wo.work_order_planned_date - wo.work_order_appointment_data), 1) AS "Среднее время ремонта, дн.",
                        COALESCE(SUM(wo.work_order_price::numeric), 0) AS "Общая стоимость работ, руб."
                    FROM work_order wo
                    JOIN employee e ON wo.employee_fullname = e.employee_fullname
                    WHERE (wo.work_order_status IN ('Завершен', 'Завершён', 'Готов к выдаче'))
                      -- Поиск сотрудников, у которых в должности написано "Инженер" или "Диагност"
                      AND (LOWER(e.employee_position) LIKE '%инженер%' OR LOWER(e.employee_position) LIKE '%диагност%')
                    GROUP BY e.employee_fullname, e.employee_position
                    ORDER BY "Кол-во завершённых заказов" DESC
                """)
                
                if not report2_df.empty:
                    display_rep2 = report2_df.copy()
                    display_rep2["Общая стоимость работ, руб."] = display_rep2["Общая стоимость работ, руб."].apply(lambda x: f"{x:,.0f} ₽")
                    st.dataframe(display_rep2, use_container_width=True, hide_index=True)
                else:
                    st.warning("Нет завершенных заказов для анализа.")


    # --- ОТЧЕТ 3 (Строго для Директора) ---
    elif report_type == "Отчет №3: Анализ оборачиваемости запчастей":
        # Двойная защитная проверка роли на бэкенде
        if "директор" not in user_role:
            st.error("Ошибка доступа! Просмотр этого отчета доступен только Директору.")
        else:
            st.subheader("Топ-5 самых востребованных запчастей")
            col1, col2 = st.columns(2)
            start_date = col1.date_input("С", datetime(2023, 1, 1))
            end_date = col2.date_input("По", datetime.today())
            
            if st.button("Сгенерировать диаграмму"):
                report3_df = run_query("""
                    SELECT p.part_name AS "Наименование запчасти", COUNT(r.part_article) AS "Использовано единиц"
                    FROM requires r
                    JOIN part p ON r.part_article = p.part_article
                    -- ИСПРАВЛЕНО: связь таблиц шла сама на себя, теперь r.work_order_id = wo.work_order_id
                    JOIN work_order wo ON r.work_order_id = wo.work_order_id
                    WHERE wo.work_order_planned_date BETWEEN %s AND %s
                    GROUP BY p.part_name
                    ORDER BY "Использовано единиц" DESC
                    LIMIT 5
                """, (start_date, end_date))
                
                if not report3_df.empty:
                    fig = px.bar(
                        report3_df, 
                        x="Наименование запчасти", 
                        y="Использовано единиц", 
                        title="Анализ оборачиваемости запчастей (Топ-5)",
                        text="Использовано единиц",
                        color="Использовано единиц",
                        color_continuous_scale=px.colors.sequential.Teal
                    )
                    fig.update_layout(xaxis_title="Типы запчастей", yaxis_title="Количество использованных единиц")
                    st.plotly_chart(fig, use_container_width=True)
                    st.dataframe(report3_df, use_container_width=True, hide_index=True)
                else:
                    st.warning("В выбранном периоде запчасти не расходовались.")

# ====================== 6. ДОБАВЛЕНИЕ СОТРУДНИКА ======================
elif menu == "Добавить сотрудника":
    # Дополнительная проверка безопасности, если кто-то подменит переменную menu
    if role != "Директор":
        st.error("Доступ запрещен. Эту страницу может просматривать только Директор.")
    else:
        st.title("Управление персоналом")
        st.subheader("Регистрация нового сотрудника в системе")

        # Форма для ввода данных
        with st.form("add_employee_form"):
            fullname = st.text_input("ФИО сотрудника:", placeholder="Иванов Иван Иванович")
            position = st.text_input("Должность:", placeholder="Мастер / Инженер / Администратор")
            password = st.text_input("Пароль:", type="password", placeholder="Минимум 6 символов")
            
            submit_btn = st.form_submit_button("Зарегистрировать сотрудника")

            if submit_btn:
                # 1. Проверяем, что все поля заполнены
                if not fullname.strip() or not position.strip() or not login.strip() or not password.strip():
                    st.error("Ошибка: Все поля обязательны для заполнения!")
                
                else:
                    # 2. Проверяем в БД, не занят ли логин (чтобы избежать ошибок Unique Constraint)
                    # Внимание: Проверьте названия колонок (employee_login) под вашу структуру БД
                    existing_user = run_query(
                        "SELECT employee_fullname FROM employee WHERE employee_login = %s", 
                        (login.strip(),)
                    )
                    
                    if not existing_user.empty:
                        st.error(f"Пользователь с логином «{login}» уже существует в системе! Придумайте другой.")
                    
                    else:
                        # 3. Записываем нового сотрудника в базу
                        execute_query("""
                            INSERT INTO employee (employee_fullname, employee_position, employee_login, employee_password)
                            VALUES (%s, %s, %s, %s)
                        """, (fullname.strip(), position.strip(), login.strip(), password.strip()))
                        
                        st.success(f"Сотрудник {fullname} успешно добавлен на должность «{position}»!")
                        
                        # Небольшая пауза, чтобы директор успел увидеть сообщение об успехе перед очисткой формы
                        import time
                        time.sleep(1)
                        st.rerun()
