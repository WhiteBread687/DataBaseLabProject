-- Change replace_me to your chosen password before running, and match .env.
CREATE USER IF NOT EXISTS 'student_app'@'localhost' IDENTIFIED BY 'replace_me';
GRANT SELECT, INSERT, UPDATE, DELETE ON student_task_manager.* TO 'student_app'@'localhost';
