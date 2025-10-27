CREATE TABLE IF NOT EXISTS positions (
  position_id INT AUTO_INCREMENT PRIMARY KEY,
  inst_id INT NOT NULL,
  title VARCHAR(255) NOT NULL COMMENT 'Position title',
  department VARCHAR(255) NOT NULL COMMENT 'Organization or department name',
  start_date VARCHAR(50) NOT NULL COMMENT 'Start date',
  end_date VARCHAR(50) NOT NULL COMMENT 'End date',
  FOREIGN KEY (inst_id) REFERENCES institutions(inst_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
