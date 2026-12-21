-- 结果表新增关键词与提示词主键字段（幂等）
ALTER TABLE qianfan_result ADD COLUMN IF NOT EXISTS keyword TEXT;
ALTER TABLE qianfan_result ADD COLUMN IF NOT EXISTS prompt_id INTEGER;
ALTER TABLE deepseek_result ADD COLUMN IF NOT EXISTS keyword TEXT;
ALTER TABLE deepseek_result ADD COLUMN IF NOT EXISTS prompt_id INTEGER;
