-- 百度千帆结果表
CREATE TABLE IF NOT EXISTS qianfan_result (
  id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  company_id INTEGER NOT NULL,
  company_name TEXT NOT NULL,
  company_credit_code TEXT NOT NULL,
  content TEXT NOT NULL,
  finish_reason TEXT NOT NULL,
  usage TEXT NOT NULL,
  data_owner TEXT NOT NULL,
  ai_provider TEXT NOT NULL,
  search_time DATE NOT NULL,
  next_update_time DATE NOT NULL,
  UNIQUE (company_credit_code, data_owner)
);

-- 百度千帆结果详情表
CREATE TABLE IF NOT EXISTS qianfan_result_detail (
  id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  company_credit_code TEXT NOT NULL,
  data_owner TEXT NOT NULL,
  content TEXT,
  date TEXT,
  icon TEXT,
  image TEXT,
  title TEXT,
  type TEXT,
  url TEXT NOT NULL,
  video TEXT,
  web_anchor TEXT,
  website TEXT,
  tag_count INTEGER NOT NULL DEFAULT 0,
  UNIQUE (company_credit_code, data_owner, url)
);

CREATE INDEX IF NOT EXISTS idx_qianfan_result_detail_url
  ON qianfan_result_detail (url);

-- 深度求索结果表
CREATE TABLE IF NOT EXISTS deepseek_result (
  id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  company_id INTEGER NOT NULL,
  company_name TEXT NOT NULL,
  company_credit_code TEXT NOT NULL,
  content TEXT NOT NULL,
  finish_reason TEXT NOT NULL,
  usage TEXT NOT NULL,
  data_owner TEXT NOT NULL,
  ai_provider TEXT NOT NULL,
  search_time DATE NOT NULL,
  next_update_time DATE NOT NULL,
  UNIQUE (company_credit_code, data_owner)
);

-- 深度求索结果详情表（字段按 deepseek annotations 实际结构定义）
CREATE TABLE IF NOT EXISTS deepseek_result_detail (
  id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  company_credit_code TEXT NOT NULL,
  data_owner TEXT NOT NULL,
  type TEXT,
  url TEXT NOT NULL,
  title TEXT,
  content TEXT,
  tag_count INTEGER NOT NULL DEFAULT 0,
  UNIQUE (company_credit_code, data_owner, url)
);

CREATE INDEX IF NOT EXISTS idx_deepseek_result_detail_url
  ON deepseek_result_detail (url);
