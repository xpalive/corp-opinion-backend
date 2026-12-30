-- 企业舆情结果缓存表增加后置 AI 筛选器的分析结果字段

ALTER TABLE opinion_result_cache
  ADD COLUMN IF NOT EXISTS analysis_result TEXT;
