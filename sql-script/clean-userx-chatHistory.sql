-- clean user_id = 1 chat history, for better llm testing

BEGIN;

-- 1. Clean up blob data associated with LangGraph cached states (linked by thread_id)
DELETE FROM checkpoint_blobs
WHERE thread_id IN (
SELECT session_id FROM user_conversations WHERE user_id = '1'
);

-- 2. Clean up LangGraph write records (linked by thread_id)
DELETE FROM checkpoint_writes
WHERE thread_id IN (
SELECT session_id FROM user_conversations WHERE user_id = '1'
);

-- 3. Clean up the main LangGraph checkpoints table (linked by thread_id)
DELETE FROM checkpoints
WHERE thread_id IN (
SELECT session_id FROM user_conversations WHERE user_id = '1'
);

-- 4. Clean up business-specific Q&A message records (linked by session_id)
DELETE FROM messages
WHERE session_id IN (
SELECT session_id FROM user_conversations WHERE user_id = '1'
);

-- 5. Finally, clean up all sessions belonging to this specific user_id
DELETE FROM user_conversations
WHERE user_id = '1';

COMMIT;