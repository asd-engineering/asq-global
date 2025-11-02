select  true
from    organisation o
where   o.coc = :kvk_number
and     :kvk_number is not null;
