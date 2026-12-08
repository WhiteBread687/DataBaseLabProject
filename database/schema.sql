CREATE DATABASE IF NOT EXISTS student_task_manager CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE student_task_manager;
CREATE TABLE IF NOT EXISTS users (
 user_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 name VARCHAR(150) NOT NULL,
 email VARCHAR(254) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS assignments (
 assignment_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 user_id INT UNSIGNED NOT NULL,
 assignment_name VARCHAR(150) NOT NULL,
 course VARCHAR(100) NOT NULL,
 point_total INT UNSIGNED NOT NULL,
 date_added DATE NOT NULL,
 date_assigned DATE NULL,
 date_due DATE NOT NULL,
 description TEXT NOT NULL,
 FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
 INDEX idx_user_due (user_id, date_due)
) ENGINE=InnoDB;
