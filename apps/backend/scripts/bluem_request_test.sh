data='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<IBANCheckInterface xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" type="TransactionRequest" mode="direct" senderID="S1284" version="1.0" createDateTime="2019-06-27T12:00:12.000Z" messageCount="1" xsi:noNamespaceSchemaLocation="../IBANCheckInterface.xsd">
	<IBANCheckTransactionRequest>
		<IBAN>NL59INGB0748545824</IBAN>
		<AssumedName>Zeland</AssumedName>
		<DebtorReference>12345678</DebtorReference>
	</IBANCheckTransactionRequest>
</IBANCheckInterface>'
accessToken='00007d00962f0035710146000147e3073500b296647d4ae5'
date=$(date -u +%a,\ %d\ %b\ %Y\ %H:%M:%S\ GMT)
type='INX'
sender_id='S1284'
bluem_id='BSP1'
file_name="${type}-${sender_id}-${bluem_id}-20200304175800000.xml" # <interfaceID>-<sourceSystemID>-<targetSystemID>-<<yyyymmddHHMMssSSS>.xml
curl -v \
-H  "x-ttrs-date: $date" \
-H  'x-ttrs-files-count: 1' \
-H  "x-ttrs-filename: ${file_name}" \
-H  "type=$type" \
-H  'Content-Type: application/xml;type=INX;charset=UTF-8' \
-H  'Accept: application/xml' \
-H  "SenderID: ${sender_id}" \
-X POST --data-raw "${data}" "https://test.viamijnbank.net/icr/createTransactionWithToken?token=${accessToken}"
