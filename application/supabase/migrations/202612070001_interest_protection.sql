-- Stable client request id makes retries idempotent. Rate limit state stays server-side.
ALTER TABLE public."INTERESSETILKENDEGIVELSE"
  ADD COLUMN IF NOT EXISTS request_id UUID;

CREATE UNIQUE INDEX IF NOT EXISTS idx_interesse_request_id
  ON public."INTERESSETILKENDEGIVELSE" (request_id)
  WHERE request_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS public.interest_rate_limits (
  ip_hash TEXT PRIMARY KEY,
  window_started_at TIMESTAMPTZ NOT NULL,
  request_count INTEGER NOT NULL DEFAULT 0
);
ALTER TABLE public.interest_rate_limits ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.interest_rate_limits FROM anon, authenticated;

CREATE OR REPLACE FUNCTION public.check_interest_rate_limit(p_ip_hash TEXT)
RETURNS BOOLEAN
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE allowed BOOLEAN;
BEGIN
  INSERT INTO public.interest_rate_limits (ip_hash, window_started_at, request_count)
  VALUES (p_ip_hash, now(), 1)
  ON CONFLICT (ip_hash) DO UPDATE SET
    window_started_at = CASE
      WHEN public.interest_rate_limits.window_started_at < now() - interval '1 hour' THEN now()
      ELSE public.interest_rate_limits.window_started_at END,
    request_count = CASE
      WHEN public.interest_rate_limits.window_started_at < now() - interval '1 hour' THEN 1
      ELSE public.interest_rate_limits.request_count + 1 END;

  SELECT request_count <= 5 INTO allowed
  FROM public.interest_rate_limits WHERE ip_hash = p_ip_hash;
  RETURN allowed;
END;
$$;
REVOKE ALL ON FUNCTION public.check_interest_rate_limit(TEXT) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.check_interest_rate_limit(TEXT) TO service_role;
