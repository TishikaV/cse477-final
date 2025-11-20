CREATE TABLE IF NOT EXISTS feedback (
    comment_id INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(255) NOT NULL,
    email      VARCHAR(255) NOT NULL,
    comment    TEXT NOT NULL,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB
  DEFAULT CHARSET=latin1
  COMMENT='User feedback about the website (name, email, comment text)';
