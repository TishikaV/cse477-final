CREATE TABLE IF NOT EXISTS experiences (
  experience_id INT AUTO_INCREMENT PRIMARY KEY,
  position_id INT NOT NULL,
  description TEXT NOT NULL,
  FOREIGN KEY (position_id) REFERENCES positions(position_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
