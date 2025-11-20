CREATE TABLE IF NOT EXISTS experiences (
    experience_id INT AUTO_INCREMENT PRIMARY KEY,
    position_id   INT NOT NULL,
    name          VARCHAR(255) NOT NULL,   -- name of the experience
    description   TEXT,                    -- description of the experience
    hyperlink     VARCHAR(500),            -- link to more info
    start_date    DATE,
    end_date      DATE,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_experiences_positions
        FOREIGN KEY (position_id)
        REFERENCES positions(position_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=latin1
  COMMENT='Experiences under each position (e.g., specific projects or roles)';
