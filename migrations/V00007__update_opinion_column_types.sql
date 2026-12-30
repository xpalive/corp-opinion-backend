-- 调整企业舆情结果/详情及缓存表的字段数据类型
-- 1. usage 由 TEXT 改为 JSONB
-- 2. date 由 TEXT 改为 TIMESTAMPTZ
-- 3. 主键、外键及关联 ID 字段由 INTEGER 改为 BIGINT

-- 先移除外键约束，便于调整关联字段类型
ALTER TABLE opinion_result_detail
  DROP CONSTRAINT IF EXISTS opinion_result_detail_result_id_fkey;

ALTER TABLE opinion_result_detail_tag
  DROP CONSTRAINT IF EXISTS opinion_result_detail_tag_detail_id_fkey;

ALTER TABLE opinion_result_detail_cache
  DROP CONSTRAINT IF EXISTS opinion_result_detail_cache_result_id_fkey;

-- 调整数据类型
ALTER TABLE opinion_result
  ALTER COLUMN id TYPE BIGINT,
  ALTER COLUMN company_id TYPE BIGINT,
  ALTER COLUMN prompt_id TYPE BIGINT,
  ALTER COLUMN usage TYPE JSONB USING COALESCE(NULLIF(usage, ''), '{}')::jsonb;

ALTER SEQUENCE IF EXISTS opinion_result_id_seq AS BIGINT;

ALTER TABLE opinion_result_detail
  ALTER COLUMN id TYPE BIGINT,
  ALTER COLUMN result_id TYPE BIGINT,
  ALTER COLUMN date TYPE TIMESTAMPTZ
    USING NULLIF(BTRIM(date), '')::timestamptz;

ALTER SEQUENCE IF EXISTS opinion_result_detail_id_seq AS BIGINT;

ALTER TABLE opinion_result_detail_tag
  ALTER COLUMN id TYPE BIGINT,
  ALTER COLUMN detail_id TYPE BIGINT;

ALTER SEQUENCE IF EXISTS opinion_result_detail_tag_id_seq AS BIGINT;

ALTER TABLE opinion_result_cache
  ALTER COLUMN id TYPE BIGINT,
  ALTER COLUMN company_id TYPE BIGINT,
  ALTER COLUMN prompt_id TYPE BIGINT,
  ALTER COLUMN usage TYPE JSONB USING COALESCE(NULLIF(usage, ''), '{}')::jsonb;

ALTER SEQUENCE IF EXISTS opinion_result_cache_id_seq AS BIGINT;

ALTER TABLE opinion_result_detail_cache
  ALTER COLUMN id TYPE BIGINT,
  ALTER COLUMN result_id TYPE BIGINT,
  ALTER COLUMN date TYPE TIMESTAMPTZ
    USING NULLIF(BTRIM(date), '')::timestamptz;

ALTER SEQUENCE IF EXISTS opinion_result_detail_cache_id_seq AS BIGINT;

-- 恢复外键约束
ALTER TABLE opinion_result_detail
  ADD CONSTRAINT opinion_result_detail_result_id_fkey
  FOREIGN KEY (result_id) REFERENCES opinion_result(id) ON DELETE CASCADE;

ALTER TABLE opinion_result_detail_tag
  ADD CONSTRAINT opinion_result_detail_tag_detail_id_fkey
  FOREIGN KEY (detail_id) REFERENCES opinion_result_detail(id) ON DELETE CASCADE;

ALTER TABLE opinion_result_detail_cache
  ADD CONSTRAINT opinion_result_detail_cache_result_id_fkey
  FOREIGN KEY (result_id) REFERENCES opinion_result_cache(id) ON DELETE CASCADE;
