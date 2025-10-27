CREATE TABLE IF NOT EXISTS experiences (
    experience_id INT AUTO_INCREMENT PRIMARY KEY,
    position_id INT,
    name VARCHAR(255),
    description TEXT,
    hyperlink VARCHAR(255),
    start_date DATE,
    end_date DATE,
    FOREIGN KEY (position_id) REFERENCES positions(position_id)
);
