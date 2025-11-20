CREATE TABLE IF NOT EXISTS positions (
    position_id     INT AUTO_INCREMENT PRIMARY KEY,
    institution_id  INT NOT NULL,
    title           VARCHAR(255) NOT NULL,
    responsibilities TEXT,
    start_date      DATE,
    end_date        DATE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_positions_institutions
        FOREIGN KEY (institution_id)
        REFERENCES institutions(institution_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=latin1
  COMMENT='Positions held at each institution (e.g., Student, Intern, Instructor)';
