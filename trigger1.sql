CREATE OR REPLACE FUNCTION update_order_sum()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE ord
    SET ord_summ = ord_summ + (SELECT part_price::DECIMAL FROM part WHERE part_article = NEW.part_article)
    WHERE ord_number = NEW.ord_number;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_update_order_sum
AFTER INSERT ON contains
FOR EACH ROW
EXECUTE FUNCTION update_order_sum();
