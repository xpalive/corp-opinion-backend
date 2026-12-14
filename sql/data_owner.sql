-- 数据归属表
CREATE TABLE IF NOT EXISTS data_owner (
  id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL,
  name TEXT NOT NULL,
  sort INTEGER NOT NULL DEFAULT 0
);

-- 初始化数据
INSERT INTO data_owner (code, name, sort) VALUES
  ('zzycnjc', '制造业产能监控', 0),
  ('fxjr', '风险金融平台', 1);
