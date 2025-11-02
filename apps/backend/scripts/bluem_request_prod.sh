#!/bin/bash
data='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<IBANCheckInterface xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" type="TransactionRequest" mode="direct" senderID="S1284" version="1.0" createDateTime="2019-06-27T12:00:12.000Z" messageCount="1" xsi:noNamespaceSchemaLocation="../IBANCheckInterface.xsd">
	<IBANCheckTransactionRequest>
		<IBAN>NL57BUNQ2207971627</IBAN>
		<AssumedName>ASQ Global B.V.</AssumedName>
		<DebtorReference>12345678</DebtorReference>
	</IBANCheckTransactionRequest>
</IBANCheckInterface>'
accessToken='f34f0a00763014007201f40000f5df07e0143001a20a00f3'
date=$(date -u +%a,\ %d\ %b\ %Y\ %H:%M:%S\ GMT)
type='INX'
sender_id='S1284'
bluem_id='BSP1'
file_name="${type}-${sender_id}-${bluem_id}-20200624105800000.xml" # <interfaceID>-<sourceSystemID>-<targetSystemID>-<<yyyymmddHHMMssSSS>.xml
curl -v \
-H  "x-ttrs-date: $date" \
-H  'x-ttrs-files-count: 1' \
-H  "x-ttrs-filename: ${file_name}" \
-H  "type=$type" \
-H  'Content-Type: application/xml;type=INX;charset=UTF-8' \
-H  'Accept: application/xml' \
-H  "SenderID: ${sender_id}" \
-X POST --data-raw "${data}" "https://viamijnbank.net/icr/createTransactionWithToken?token=${accessToken}"



#b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><IBANCheckInterface mode="direct" senderID="S1284" version="1.0" createDateTime="2020-06-25T10:20:05.664Z" messageCount="1" type="TransactionResponse"><IBANCheckTransactionResponse entranceCode="S128420200625102005650"><IBAN>NL59INGB0008513909</IBAN><AssumedName>ASQ Global B.V.</AssumedName><DebtorReference>12345678</DebtorReference><IBANCheckResult><IBANResult>KNOWN</IBANResult><NameResult>MATCHING</NameResult><AccountStatus>ACTIVE</AccountStatus></IBANCheckResult><AccountDetails><AccountType>ORGANISATION</AccountType><IsJointAccount>false</IsJointAccount><NumberOfAccountHolders>1</NumberOfAccountHolders><CountryName>Netherlands</CountryName></AccountDetails></IBANCheckTransactionResponse></IBANCheckInterface>'
