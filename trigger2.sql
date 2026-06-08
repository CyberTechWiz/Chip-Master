CREATE OR REPLACE FUNCTION check_completion_date()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.work_order_status = 'Завершён' AND 
       NEW.work_order_planned_date < OLD.work_order_appointment_data THEN
        RAISE EXCEPTION 'Дата завершения не может быть раньше даты назначения!';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_check_completion_date
BEFORE UPDATE ON work_order
FOR EACH ROW
EXECUTE FUNCTION check_completion_date();
