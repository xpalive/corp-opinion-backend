-- 企业舆情结果表 keyword 字段重命名为 data_category（幂等）
DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'opinion_result'
      AND column_name = 'keyword'
  ) THEN
    ALTER TABLE opinion_result RENAME COLUMN keyword TO data_category;
  END IF;
END $$;
