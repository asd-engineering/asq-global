-- Updates `account` records with specified `chat_token` value

with _prepared_chat_tokens(:values__names) as (
    values :values
)
update      account a
set         chat_token = p.chat_token
from        _prepared_chat_tokens p
where       a.account_id = p.account_id
returning   a.*;
