-- Updates specific `account` record with specified `chat_token` value

update      account a
set         chat_token = :chat_token
where       a.account_id = :account_id
returning   a.*;
