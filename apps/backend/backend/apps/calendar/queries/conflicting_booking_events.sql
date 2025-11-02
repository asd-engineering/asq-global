-- Retrieve all `booking` records matching the given hashes

select  b.*
from    booking b
where   b.booking_hash in :hashes;
