-- 将分供应商结果表/详情表的历史数据合并迁移到 opinion_result / opinion_result_detail（幂等）
-- 执行前请先执行 company_opinion.sql 创建新表（psql -f sql/company_opinion.sql）

DO $$
BEGIN
  IF to_regclass('public.qianfan_result') IS NULL
     OR to_regclass('public.qianfan_result_detail') IS NULL THEN
    RETURN;
  END IF;

  ALTER TABLE qianfan_result ADD COLUMN IF NOT EXISTS keyword TEXT;
  ALTER TABLE qianfan_result ADD COLUMN IF NOT EXISTS prompt_id INTEGER;

  INSERT INTO opinion_result (
    company_id, company_name, company_credit_code, content, finish_reason, usage,
    data_owner, ai_provider, search_time, next_update_time, data_category, prompt_id
  )
  SELECT
    company_id, company_name, company_credit_code, content, finish_reason, usage,
    data_owner, ai_provider, search_time, next_update_time, keyword, prompt_id
  FROM qianfan_result
  ON CONFLICT (company_credit_code, data_owner, ai_provider) DO NOTHING;

  INSERT INTO opinion_result_detail (
    result_id, url, title, content, type, date, icon, image, video,
    web_anchor, website, tag_count
  )
  SELECT
    r.id, d.url, d.title, d.content, d.type, d.date, d.icon, d.image, d.video,
    d.web_anchor, d.website, d.tag_count
  FROM qianfan_result_detail d
  JOIN qianfan_result q
    ON q.company_credit_code = d.company_credit_code
   AND q.data_owner = d.data_owner
  JOIN opinion_result r
    ON r.company_credit_code = q.company_credit_code
   AND r.data_owner = q.data_owner
   AND r.ai_provider = q.ai_provider
  ON CONFLICT (result_id, url) DO NOTHING;
END $$;

DO $$
BEGIN
  IF to_regclass('public.deepseek_result') IS NULL
     OR to_regclass('public.deepseek_result_detail') IS NULL THEN
    RETURN;
  END IF;

  ALTER TABLE deepseek_result ADD COLUMN IF NOT EXISTS keyword TEXT;
  ALTER TABLE deepseek_result ADD COLUMN IF NOT EXISTS prompt_id INTEGER;

  INSERT INTO opinion_result (
    company_id, company_name, company_credit_code, content, finish_reason, usage,
    data_owner, ai_provider, search_time, next_update_time, data_category, prompt_id
  )
  SELECT
    company_id, company_name, company_credit_code, content, finish_reason, usage,
    data_owner, ai_provider, search_time, next_update_time, keyword, prompt_id
  FROM deepseek_result
  ON CONFLICT (company_credit_code, data_owner, ai_provider) DO NOTHING;

  INSERT INTO opinion_result_detail (
    result_id, url, title, content, type, tag_count
  )
  SELECT
    r.id, d.url, d.title, d.content, d.type, d.tag_count
  FROM deepseek_result_detail d
  JOIN deepseek_result q
    ON q.company_credit_code = d.company_credit_code
   AND q.data_owner = d.data_owner
  JOIN opinion_result r
    ON r.company_credit_code = q.company_credit_code
   AND r.data_owner = q.data_owner
   AND r.ai_provider = q.ai_provider
  ON CONFLICT (result_id, url) DO NOTHING;
END $$;

-- 核对迁移结果（可选）：
-- SELECT ai_provider, COUNT(*) FROM opinion_result GROUP BY ai_provider;
-- SELECT COUNT(*) FROM opinion_result_detail;
-- 确认无误后可手动删除旧表：
-- DROP TABLE IF EXISTS qianfan_result_detail, qianfan_result, deepseek_result_detail, deepseek_result;
