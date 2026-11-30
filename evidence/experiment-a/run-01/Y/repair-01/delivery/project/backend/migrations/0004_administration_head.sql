CREATE TABLE administration_head (
    slot INTEGER PRIMARY KEY CHECK (slot = 1),
    account_id INTEGER NOT NULL UNIQUE REFERENCES accounts(id),
    version INTEGER NOT NULL CHECK (version >= 1)
);

CREATE TRIGGER head_insert_guard BEFORE INSERT ON administration_head
BEGIN
    SELECT RAISE(ABORT, 'head already exists')
    WHERE EXISTS (SELECT 1 FROM administration_head);
    SELECT RAISE(ABORT, 'head requires active admin')
    WHERE NOT EXISTS (SELECT 1 FROM accounts WHERE id = NEW.account_id
                      AND membership_status = 'active' AND management_role = 'admin');
END;

CREATE TRIGGER head_update_guard BEFORE UPDATE ON administration_head
BEGIN
    SELECT RAISE(ABORT, 'head requires active admin')
    WHERE NOT EXISTS (SELECT 1 FROM accounts WHERE id = NEW.account_id
                      AND membership_status = 'active' AND management_role = 'admin');
END;

CREATE TRIGGER head_delete_guard BEFORE DELETE ON administration_head
BEGIN
    SELECT RAISE(ABORT, 'head cannot be deleted');
END;

CREATE TRIGGER head_account_update_guard BEFORE UPDATE ON accounts
WHEN EXISTS (SELECT 1 FROM administration_head WHERE account_id = OLD.id)
     AND (NEW.id != OLD.id OR NEW.membership_status != 'active' OR NEW.management_role != 'admin')
BEGIN
    SELECT RAISE(ABORT, 'current head cannot be demoted or revoked');
END;

CREATE TRIGGER head_account_delete_guard BEFORE DELETE ON accounts
WHEN EXISTS (SELECT 1 FROM administration_head WHERE account_id = OLD.id)
BEGIN
    SELECT RAISE(ABORT, 'current head cannot be deleted');
END;

CREATE TRIGGER head_account_replace_guard BEFORE INSERT ON accounts
WHEN EXISTS (SELECT 1 FROM administration_head WHERE account_id = NEW.id)
     AND (NEW.membership_status != 'active' OR NEW.management_role != 'admin')
BEGIN
    SELECT RAISE(ABORT, 'current head must remain active admin');
END;
