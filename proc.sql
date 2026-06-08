CREATE OR REPLACE PROCEDURE create_supplier_order(
    p_employee_name VARCHAR(30),   -- Кто заказывает
    p_part_article VARCHAR(30),    -- Какую деталь
    p_supplier_name VARCHAR(50),   -- У какого поставщика
    p_quantity INT DEFAULT 1,      -- Сколько штук
    p_work_order_id INT DEFAULT NULL  -- Опционально: для какого ремонта
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_ord_number INT;
    v_part_price DECIMAL;
    v_part_name VARCHAR(30);
    v_part_stock INT;
    v_supplier_exists BOOLEAN;
BEGIN
    -- ========== ВАЛИДАЦИЯ ==========
    -- 1. Проверка сотрудника
    IF NOT EXISTS(SELECT 1 FROM employee WHERE employee_fullname = p_employee_name) THEN
        RAISE EXCEPTION 'Сотрудник "%" не найден', p_employee_name;
    END IF;
    -- 2. Проверка детали
    IF NOT EXISTS(SELECT 1 FROM part WHERE part_article = p_part_article) THEN
        RAISE EXCEPTION 'Деталь "%" не найдена в каталоге', p_part_article;
    END IF;
    -- 3. Проверка поставщика
    SELECT EXISTS(SELECT 1 FROM supplier WHERE supplier_name = p_supplier_name)
    INTO v_supplier_exists;
    IF NOT v_supplier_exists THEN
        RAISE EXCEPTION 'Поставщик "%" не найден', p_supplier_name;
    END IF;
    -- 4. Проверка work_order
    IF p_work_order_id IS NOT NULL THEN
        IF NOT EXISTS(SELECT 1 FROM work_order WHERE work_order_id = p_work_order_id) THEN
            RAISE EXCEPTION 'Заявка на ремонт №% не найдена', p_work_order_id;
        END IF;
    END IF;
    -- 5. Получаем информацию о детали
    SELECT part_name, part_price::DECIMAL, part_number
    INTO v_part_name, v_part_price, v_part_stock
    FROM part WHERE part_article = p_part_article;
    -- 6. Проверяем, стоит ли заказывать
    IF v_part_stock >= p_quantity AND p_work_order_id IS NULL THEN
        RAISE NOTICE 'Внимание: Деталь "%" уже есть на складе (% шт.). Заказывать не обязательно.',
                     v_part_name, v_part_stock;
    END IF;
    -- ========== ТРАНЗАКЦИЯ ==========
    -- 1. Создаём заказ поставщику
    INSERT INTO ord (
        employee_fullname,
        ord_date,
        ord_status,
        ord_summ
    ) VALUES (
        p_employee_name,
        CURRENT_DATE,
        FALSE,  -- Не выполнен (ждём поставки)
        v_part_price * p_quantity  -- Сумма по нашей цене
    ) RETURNING ord_number INTO v_ord_number;
    RAISE NOTICE 'Создан заказ поставщику №%', v_ord_number;
    -- 2. Добавляем деталь в заказ
    INSERT INTO contains (
        ord_number,
        part_article,
        contains_number
    ) VALUES (
        v_ord_number,
        p_part_article,
        p_quantity::VARCHAR
    );
    RAISE NOTICE 'В заказ добавлена деталь "%" (% шт.)', v_part_name, p_quantity;
    -- 3. Связываем с поставщиком
    INSERT INTO performs2 (
        supplier_name,
        ord_number
    ) VALUES (
        p_supplier_name,
        v_ord_number
    );
    RAISE NOTICE 'Заказ связан с поставщиком "%"', p_supplier_name;
    -- 4. Если заказ для конкретного ремонта - создаём связь
    IF p_work_order_id IS NOT NULL THEN
        -- Проверяем, не создана ли уже связь
        IF NOT EXISTS(
            SELECT 1 FROM requires 
            WHERE "work_order_id" = p_work_order_id
            AND part_article = p_part_article
        ) THEN
            INSERT INTO requires (
                "work_order_id",
                part_article
            ) VALUES (
                p_work_order_id,
                p_part_article
            );
            RAISE NOTICE 'Заказ привязан к заявке на ремонт №%', p_work_order_id;
            -- Обновляем статус заявки
            UPDATE work_order
            SET work_order_status = 'Ожидает деталь'
            WHERE work_order_id = p_work_order_id;
        END IF;
    END IF;
    -- ========== ИТОГ ==========
    RAISE NOTICE 'ЗАКАЗ У ПОСТАВЩИКА СОЗДАН';
    RAISE NOTICE 'Номер заказа: №%', v_ord_number;
    RAISE NOTICE 'Поставщик: %', p_supplier_name;
    RAISE NOTICE 'Деталь: "%" (арт. %)', v_part_name, p_part_article;
    RAISE NOTICE 'Количество: % шт.', p_quantity;
    RAISE NOTICE 'Сумма заказа: % руб.', v_part_price * p_quantity;
    RAISE NOTICE 'Дата: %', CURRENT_DATE;
    IF p_work_order_id IS NOT NULL THEN
        RAISE NOTICE 'Для ремонта: №%', p_work_order_id;
    ELSE
        RAISE NOTICE 'Тип: Складской заказ (пополнение)';
    END IF;
EXCEPTION
    WHEN OTHERS THEN
        -- ROLLBACK происходит автоматически при ошибке
        RAISE EXCEPTION 'Ошибка создания заказа: %', SQLERRM;
END;
$$;
