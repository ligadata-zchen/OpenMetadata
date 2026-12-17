// GENERATED COPY - DO NOT EDIT.
// Source: Compiler/src/main/antlr4/DIDSL.g4
// Java action blocks stripped for the ANTLR Python3 target by scripts/gen_parser.py.
grammar DIDSL;

import DIDSLLex;

packageKey: PACKAGE;
selectOrCreate: 'selectOrCreate' | 'SelectOrCreate' | 'selectORcreate' | 'SELECTorCREATE' | 'selectorcreate' | 'selectOrcreate';
didslStart: packageBase? (diPackageDef | generalPackageDef | generalDef)+;
generalDef: queryDef | envExtend | schemaDef | importPkg | topSimpleConfig | funcDeclStmt | headerCodeStmt | codeStmt | entityDef | enumDefStmt | connectionDef; // | funcImplStmt
diPackageDef: (DATA (INTEGRATION | AGGREGATION) packageKey Identifier AS diStmts+ END);
packageBase: PACKAGE BASE IS? scopedIdentifier (WITH VERSION StringLiteral)?;

generalPackageDef: packageBase? (FUNCTION|CACHE|ENTITY)? packageKey Identifier AS generalDef* END;

diStmts: (headerCodeStmt | codeStmt | aliasStmt | funcDeclStmt | enumDefStmt | includeStmt | originDef | destDef | cacheDestDef | cacheDef |
          pipeLineDef | scheduledJobDef | envExtend | typeDefStmt |
          connectionDef | schemaDef | entityDef | importPkg | topLvlEntityUpdStmt | cachePopulateStmt);
// --- pipeline definition ---
pipeLineDef: (eventPipeLine | dimPipeLine | cachePipeline | noStagePipeLineSegDef);
topSimpleConfig: configStmt | simplifiedJsonConfig;
importPkg: IMPORT PACKAGE scopedIdentifier AS identifier;

// select msisdn, eventTS,..
// into files (path: "/path/", prefix: "xyz", max file size: 10MB) with format: (type: csv, separator: "|")
// from files { path: "/../gprs/"; dirMask: "tbl_dt=202212*"; fileMask: "*OCC*"; partitioned by tbl_dt; format: (..) }
// from table name of partitions
// from files { basePath: "/../gprs/"; dirPrefix= "tbl_dt="; dirSuffix: ["2022120",...] }
// where tbl_dt <=
queryDef: SELECT expressionList queryOutputSpec?
          FROM (fromFileSpec | fromTblSpec) whereClause? grpByClause?;
queryOutputSpec: INTO FILES OPEN_PAREN queryOutputSpecPart (SEMICOLON queryOutputSpecPart)* CLOSE_PAREN formatSpec?;
queryOutputSpecPart: prefixSpec | dirPrefixSpec | maxFileSpec | pathSpec;

pathSpec: PATH ':' StringLiteral;
maxFileSpec: MAXFILESIZE ':' sizeUnits;
prefixSpec: PREFIX ':' StringLiteral;

formatSpec: WITH FORMAT ':' OPEN_PAREN formatSpecPart+ CLOSE_PAREN;
formatSpecPart: (formatTypeSpec | separatorSpec);
formatTypeSpec: TYPE ':' (Identifier | StringLiteral);
separatorSpec: SEPARATOR ':' StringLiteral;

fromFileSpec: FILES (OPEN_BRACE fromFileSpecPart (';' fromFileSpecPart)* CLOSE_BRACE);
fromFileSpecPart: (dirPreAndSuffixSpec | dirSpecs | dirMasks | fileMasks); //  | part);    // don't allow more
dirPreAndSuffixSpec: dirPrefixSpec;
dirPrefixSpec: DIRPREFIX COLON StringLiteral;
dirSuffixSpec: DIRSUFFIX COLON stringOrStrings;
dirSpecs: (DIRECTORY | DIRECTORIES) COLON stringOrStrings;
dirMasks: DIRMASK COLON stringOrStrings;
fileMasks: FILEMASK COLON stringOrStrings;
fromTblSpec:;

attribOrVarKW: (ATTRIBUTE | VAR | VAL) IS?;
attribsOrVarsKW: (ATTRIBUTES | VARS | VALS) ARE?;

stringOrStrings: StringLiteral | OPEN_SQ_BRACE StringLiteral+ CLOSE_SQ_BRACE;
whereClause: WHERE filterExpression;
grpByClause: GROUP BY expressionList;
entityDef: DEFINE (EXTERNALLY PARTITIONED)? ENTITY scopedIdentifier AS? entityBodyDef simplifiedJsonConfig? END;
entityBodyDef: entityStmt (SEMICOLON? entityStmt)*;
entityStmt: entityAttribsDef | entityLocalAttribsDef | entityParams | entityMethod | entityMultiLevelPartDef | entityPrimaryKeyDef | entityCollectionDef;
entityMultiLevelPartDef: PARTITIONED entityPartDef (((COMMA FURTHER?) | (AND FURTHER)) entityPartDef)?;
entityPartDef: BY partitioningType (USING|OF) identifierWithOptType (COMMA identifierWithOptType)*;
entityParams: PARAMETERS ARE identifierWithOptType (COMMA identifierWithOptType)*;
// need to specify number of hashes here or wait until later?
partitioningType: DATE | HASH | DATE AND HOUR | HOUR;
entityPrimaryKeyDef: PRIMARY KEY IS entityPrimaryKeys;
entityPrimaryKeys: (identifierWithOptType | identifierWithOptTypeList | entityKeyGroup);
tblAttribPrimKeyDef: PRIMARY KEY entityPrimaryKeys;
entityKeyGroup: OPEN_PAREN entityKeySubGroup (SEMICOLON entityKeySubGroup)* CLOSE_PAREN;
entityKeySubGroup: entityKeySubGroupGrouped | entityKeySubGroupAsIdList;
entityKeySubGroupGrouped: OPEN_PAREN identifierWithOptTypeList CLOSE_PAREN;
entityKeySubGroupAsIdList: identifierWithOptTypeList;

maxUniqValues: identifierOrKW (COMMA identifierOrKW)* WITH MAX UNIQUE VALUES IntegerLiteral;
valueRange: identifierOrKW (COMMA identifierOrKW)* VALUE RANGE intLiteral TO intLiteral;

maxUniqValuesOrValueRange: (maxUniqValues | valueRange);

optimizeKeys: OPTIMIZE KEYS maxUniqValuesOrValueRange (COMMA maxUniqValuesOrValueRange)*;

updateTblAttrCond: UPDATE THIS TABLE ATTRIBUTE ONLY? WHEN logicalExp;
entityAttribsDef: (LAZY|RETAINED)? ((attribOrVarKW? (entitySingleAttribDef | aggrFnExprOrExprAsIDWithCond)) |
                                    (attribsOrVarsKW? (entityAttribDefsSimpleList | aggrFnExprOrExprAsIDList | entityMultiAttribDef | entityAttribDefsGroup)));
// entityTableDef: entityCollectionDef;
tableType : COLLECTION | LAZY? TABLE | MULTI DIMENSIONAL;
fromEntityCollectionDef: FROM tableType? Identifier joinClause?;
joinCond: (scopedIdentifier ('=' | '==') scopedIdentifier);
joinClause: (LEFT JOIN | (INNER? JOIN)) Identifier ON OPEN_PAREN joinCond (AND joinCond)* CLOSE_PAREN; // logicalExp for joinCond
entityCollectionDef: tableType ATTRIBUTE? Identifier fromEntityCollectionDef? (WITH tblAttribPrimKeyDef)? AS updateTblAttrCond? optimizeKeys? entityAttribsDef+ END;
entityAttribDefsSimpleList: entitySingleAttribDef (COMMA entitySingleAttribDef)*;
entityAttribDefsGroup: OPEN_PAREN entityAttribDefsSimpleList CLOSE_PAREN aggrTimeWindow?;

windowFuncAggrFuncWithNoArg: RANK | ROW_NUMBER;
windowFuncAggrFuncWithSingleArg: SUM /* | MIN | MAX | AVG */;
lagLeadWindowFuncAggrFunc: LAG /* | LEAD */;
countWindowFuncAggrFunc: COUNT;
windowFuncArg: identifierOrKW | STAR;

windowFuncWithNoArgHeader: windowFuncAggrFuncWithNoArg OPEN_PAREN CLOSE_PAREN;
windowFuncWithSingleArgHeader: windowFuncAggrFuncWithSingleArg OPEN_PAREN identifierOrKW CLOSE_PAREN;
lagLeadWindowFuncHeader: lagLeadWindowFuncAggrFunc OPEN_PAREN identifierOrKW (COMMA IntegerLiteral)? (COMMA literal)? CLOSE_PAREN;
countWindowFuncHeader: countWindowFuncAggrFunc OPEN_PAREN windowFuncArg CLOSE_PAREN;

windowFuncHeader: lagLeadWindowFuncHeader | windowFuncWithSingleArgHeader | countWindowFuncHeader | windowFuncWithNoArgHeader;
windowFuncPartitionBy: PARTITION BY identifierOrKW  (COMMA identifierOrKW)*;
windowFuncExpr: windowFuncHeader OVER OPEN_PAREN windowFuncPartitionBy? orderByList? CLOSE_PAREN;

keyValue: identifierOrKW | literal;
keyFilterExpression: (WHERE|WHEN) KEY IS OPEN_PAREN keyValue (COMMA keyValue)* CLOSE_PAREN (AND logicalExp)?;
aggrFnExprOrExprAsIDWithCond: aggrFnExprOrExprAsID FROM identifierOrKW (filterExpression | keyFilterExpression)?;
aggrFnExprOrExprAsIDList: aggrFnExprOrExprAsID (COMMA aggrFnExprOrExprAsID)* FROM identifierOrKW (filterExpression | keyFilterExpression)?;
aggrFnExprOrExprAsID: aggregateFuncExprAsID | exprAsID;
entitySingleAttribDef: identifierWithOptType ((IS | '=' | AS) ((aggregateExpr ((WHEN|WHERE) logicalExp)?) | entitySelectExpr | windowFuncExpr | exprRslt));
//entityMultiAttribNameDef: identifierWithPercentdOrKW;  // Handles attribute names with or without %d
//entityMultiAttribDef: OPEN_PAREN entityMultiAttribNameDef (COMMA entityMultiAttribNameDef)+ CLOSE_PAREN? ('=' | AS) (aggregateExpr | entitySelectExpr);
entityMultiAttribDef: OPEN_PAREN identifierWithPercentdOrKW (COMMA identifierWithPercentdOrKW)+ CLOSE_PAREN? ('=' | AS) (aggregateExpr | entitySelectExpr);
entityLocalAttrib:  identifierOrKwWithOptType '=' ((entitySelectExpr | exprRslt) ((WHEN|WHERE) logicalExp)?);
entityLocalAttribList: entityLocalAttrib (COMMA entityLocalAttrib)*;

entityLocalAttribsDef: (LOCAL | TEMP) ((attribOrVarKW? entityLocalAttrib) | entityLocalAttribList);
entityMethod: commonFuncDecl AS entityMethodBody;
entityMethodBody: entityMethodStmt (SEMICOLON? entityMethodStmt)* END?;
entityMethodStmt: entityIfStmt | entityCaseStmt | entityAssignmentExpr | entityForEachStmt | entityWhileStmt;
entityAssignmentExpr: ((scopedIdentifier (COMMA scopedIdentifier)*) | (OPEN_PAREN scopedIdentifier (COMMA scopedIdentifier)+ CLOSE_PAREN)) assignmentExprRslt;
entitySelectExpr: selectAggregateTopN |  selectOrderedTopN | simpleSelect;

entityIfStmt: IF logicalExp entityThenStmt entityElseStmt? END?;
entityThenStmt: THEN entityMethodStmt+;
entityElseStmt: ELSE entityMethodStmt+;
entityCaseStmt: CASE entityWhenThenStmt+ entityElseStmt? END;
entityWhenThenStmt: WHEN logicalExp THEN entityMethodStmt+;
entityForEachStmt: FOR EACH Identifier IN forRangeDef entityLoopBody;
forRangeDef: (expression (TO | UNTIL) expression) | Identifier;
entityWhileStmt: WHILE logicalExp entityLoopBody;
entityLoopBody: DO (entityMethodStmt | (entityMethodStmt+ END));

entityCreateOrSelect: identifierOrKW ('=' | IS | AS) ((CREATE OR SELECT) | (SELECT OR CREATE)| CREATE | SELECT) ENTITY FROM? scopedIdentifier (WHEN|WHERE) entityKeyCond (AND entityKeyCond)*;
entityKeyCond: (identifierOrKW ('=' | '==') expression);
entityUpdate: UPDATE identifierOrKW entityUpdateAttribs;
entityUpdateAttribs: ((ATTRIBUTES OPEN_PAREN identifierOrKW (COMMA identifierOrKW)* CLOSE_PAREN) |  (ATTRIBUTE  identifierOrKW))? paramKey entityUpdParamExprs;
paramKey: ((WITH|USING) PARAMETERS?);
entityUpdParamExprs: entityUpdParamExprList | (OPEN_PAREN entityUpdParamExprList CLOSE_PAREN);
entityUpdParamExprList: entityParamExpr (COMMA entityParamExpr)*;
entityParamExpr: ((identifierOrKW ('=' | '<-') anyExpression) | identifierOrKW);

dslTask: DEFINE TASK scopedIdentifier (WITH ARGUMENTS? argDefs )? AS taskStmts END;

// during validation don't allow
taskStmts: entityMethod | entityMethodStmt | entityAttribsDef;

// todo: different types to think about...
// uniqCnt : DISTINCT COUNT OF Long
// uniqVals: SET OF Long
// listVals: LIST OF String
// mapVals:  MAP OF Integer To String
// bitSet:   BIT SET OF SIZE 128
// avgVal:   AVG OF Long as Double
// sumVal:   SUM OF Double
//
// uniqCnt.add(msisdn); uniqCnt += msisdn
// uniqVals.add(prodId); uniqVals += prodId
// avgVal += lVal
// sumVal += dVal
//
// --- connection definition ---


connectionDef: DEFINE CONNECTION Identifier OF TYPE? connType AS simplifiedJsonConfig* END;
connType: dbSysType DB | SFTP | HDFS | UDP | API | queueSysType QUEUE | azureStorageSysType AZURE | S3 | GS | AWSS3 | fileSysType FS ;
queueSysType: KAFKA | EH | PS;
fileSysType: HDFS | SFTP;
azureStorageSysType: ADLS2 | ADLS | BLOBSTORAGE;

/*
// connectionDefToRemove: DEFINE (kafkaConnDef | dataBaseConnDef | hdfsConnDef | gsConnDef | s3ConnDef | sftpConnDef) END;
dataBaseConnDef: (DEFINE dbSysType CONNECTION Identifier AS dbConnDefStmt+ END) | (DEFINE dbSysType CONNECTION Identifier AS StringLiteral);
hdfsConnDef: DEFINE HDFS CONNECTION Identifier AS END;
gsConnDef: DEFINE GS CONNECTION Identifier AS END;
s3ConnDef: DEFINE S3 CONNECTION Identifier AS END;
sftpConnDef: DEFINE SFTP CONNECTION Identifier AS sftpConnDefStmt+ END;
kafkaConnDef: DEFINE KAFKA CONNECTION Identifier AS kafkaConnDefStmt END;
dbConnDefStmt: (DATABASE CONNECTION StringLiteral) | additionalConfigDef;

// --- sftp connection definition ---
sftpConnDefStmt: (USE sftpAnyUseStmt ((COMMA | AND) sftpAnyUseStmt)*) | sftpMaxConcurrentStmt | sftpBaseDirStmt | includeExcludeDirsFilesStmt;
sftpMaxConcurrentStmt: (MAXIMUM NUMBER OF? CONCURRENT (DIRECTORIES | FILES) TO PROCESS IS? IntegerLiteral);
sftpAnyUseStmt: sftpServerStmt | sftpUserStmt | sftpPortStmt | sftpPrivKeyStmt;
sftpServerStmt: SERVER StringLiteral;
sftpUserStmt: USER StringLiteral;
sftpPortStmt: PORT IntegerLiteral;
sftpPrivKeyStmt: PRIVATE KEY FROM (StringLiteral | functionCall);
sftpBaseDirStmt: BASE DIRECTORY IS StringLiteral;
includeExcludeDirsFilesStmt: (EXCLUDE | INCLUDE) filesDirsNamePatternMatchStmt (AND|COMMA filesDirsNamePatternMatchStmt)*;
filesDirsNamePatternMatchStmt: (FILES|DIRS) WITH NAMES THAT? (((START|END|MATCH) WITH? StringLiteral) | (CONTAIN StringLiteral));

// --- kafka connection definition ---
kafkaConnDefStmt: CONNECT TO KAFKA USING? (kerberosAuthenticationDef | kafkaBrokersDef | additionalConfigDef | maxBufSizeDef | blockTheClientDef | maxOutstandingDef)+;
kerberosAuthenticationDef: (KERBEROS AUTHENTICATION? USING? PRINCIPLE StringLiteral)
                        (KEYTAB PROFILE? FROM? FILE StringLiteral);
kafkaBrokersDef: BROKER (url StringLiteral) | (HOSTS StringLiteral+);
additionalConfigDef: USE? additional CONFIG AS additionalConfigDefKeyVal* END;
additionalConfigDefKeyVal: (KEY IS? StringLiteral AND? ((VALUES ARE? OPEN_PAREN expressionList CLOSE_PAREN) | (VALUE expression))) |
                           (StringLiteral (COLON | Arrow) (expression | OPEN_PAREN expressionList CLOSE_PAREN));
maxBufSizeDef: USE? MAXIMUM BUFFER SIZE OF IntegerLiteral (KB|MB);
maxOutstandingDef: ALLOW IntegerLiteral (MAXIMUM | MAX) OUTSTANDING MESSAGES?;
blockTheClientDef: (DO NOT)? BLOCK (THE? CLIENT)? WHEN BUFFER IS FULL;
*/
// -- simplified json config..
simplifiedJsonConfig: JSON CONFIG Identifier ((AS configStmts END) | structConfigVal);
configStmts: configStmt (COMMA? configStmt)*;
configStmt: (Identifier|StringLiteral|anyValidToken) (AS | COLON | Arrow) configVal;
configVal: simpleConfigVal | arrayConfigVal | structConfigVal | configStmt;
simpleConfigVal: intLiteral | longLiteral | floatLiteral | StringLiteral | BooleanLiteral | CharacterLiteral | Identifier | commonKeyWords;
configVals: configVal (COMMA? configVal)*;
arrayConfigVal: (ARRAY OPEN_PAREN configVals CLOSE_PAREN) | OPEN_SQ_BRACE configVals CLOSE_SQ_BRACE;
structConfigVal: OPEN_BRACE configStmts CLOSE_BRACE;
anyValidToken: DEFINE | SCHEMA | DESTINATION | DEFINITION | START | QUEUE | API | DB | SFTP | HDFS | CLASS | MESSAGE | UNIQUE |
               IN | CONSTRAINT | BETWEEN | PIPELINE | EVERYDAY | EVERYWEEK | END | URL | HOUR | HOURLY | ATTRIBUTES | ATTRIBUTE | FILTERED;

// --- schema definition ---
schemaDef: DEFINE schemaType Identifier extendIdentifier? AS ((schemaAttribDef | schemaConstraintDef) COMMA?)* END;
extendIdentifier: EXTENDS schemaType? scopedIdentifier;
schemaType: SCHEMA|CLASS|MESSAGE;

schemaConstraintDef: SCHEMA CONSTRAINT schemaConstraintClause (COMMA schemaConstraintClause)*;
schemaConstraintClause: primaryKeyDef |  eventTSConstraint | (Identifier AS (logicalExp | allNotNullClause));
allNotNullClause: ALL ATTRIBUTES? NOT NULL;
schemaAttribDef: sparseIdentifierWithOptType attribFormatSpec? attribConstraintDefs?;
sparseIdentifierWithOptType: identifierOrKW ordinalSpec? (typeBeginDelim typeSpec)?;

typeBeginDelim: (COLON | OF TYPE | AS);
typeSpec: (scopedIdentifier | ((CLASS|ENTITY) (scopedIdentifier | (OPEN_SQ_BRACE scopedIdentifier CLOSE_SQ_BRACE)))) arrayTypeSpec?;
arrayTypeSpec: OPEN_SQ_BRACE IntegerLiteral? CLOSE_SQ_BRACE;
ordinalSpec: AT IntegerLiteral;
attribFormatSpec: WITH? FORMAT StringLiteral;
attribConstraintDefs: (CONSTRAINT Identifier? attribConstraintDef (COMMA attribConstraintDef)*);
attribConstraintDef: (primaryKey | uniqueConstraintDef | NOT? (rangeConstraintDef | valueSetConstraintDef | nullConstraintDef | lookUpConstraintDef | expressionConstraintDef));
rangeConstraintDef:  BETWEEN expression AND expression;
valueSetConstraintDef: IN OPEN_PAREN expressionList CLOSE_PAREN;
eventTSConstraint: EVENT TIMESTAMP IS? expression;
nullConstraintDef: NULL;
lookUpConstraintDef: IN (Identifier | literalSet);
uniqueConstraintDef: UNIQUE;
primaryKey: PRIMARY KEY;
primaryKeyDef: primaryKey IS? primaryKeySpec;
primaryKeySpec: allAttribList | expressionList;
allAttribList: ALL ATTRIBUTES (COMMA expressionList)? exceptionAttribList?;
exceptionAttribList: EXCEPT identifierList;

expressionConstraintDef: logicalExp;

// --- scheduled job definition ---
scheduledJobDef: DEFINE JOB Identifier AS scheduledTaskDef* END;
scheduledTaskDef: SCHEDULE scheduledTask;
scheduledTask: scheduledPipeLine /* | scheduledAdhocTask | scheduledMaintainanceTask */ ;
scheduledPipeLine: (DIMENSION? SCD2?) PIPELINE Identifier schedulingInfo;
schedulingInfo: atFixedScheduledTimeDef | atRecurringScheduledTimeDef /* | onEventTriggerScheduledDef */;
atFixedScheduledTimeDef: AT exactTimeDef dayPeriodDef;
atRecurringScheduledTimeDef: EVERY timePeriodDef ((ON|DURING) dayPeriodDef)?;
exactTimeDef: IntegerLiteral (COLON IntegerLiteral)? (AM | PM)?;
dayPeriodDef: EVERYDAY | EVERYWEEK | EVERY? weekDaySet;
timePeriodDef: EVERY? (HOUR | (IntegerLiteral MINUTES)) timeRangeDef;
timeRangeDef: (BETWEEN exactTimeDef AND exactTimeDef);
weekDaySet: weekDay (COMMA weekDay)* |
            weekDay (COMMA weekDay)* (AND weekDay) |
            OPEN_PAREN weekDaySet CLOSE_PAREN;
weekDay: MONDAY | TUESDAY | WEDNESDAY | THURSDAY | FRIDAY | SATURDAY | SUNDAY;

// --- extend environment ---
// extend environment with any cache/variable/connectors/schemas
envExtend: EXTEND envType ENVIRONMENT AS (simplifiedJsonConfig | configStmt | cacheDef | schemaDef | connectionDef | typeDefStmt)* END;
envType: StringLiteral | Identifier;

// --- cache definition ---
cacheDef: DEFINE CACHE Identifier (cacheDefBasedOnSchema | cacheDefBody | cacheDefAsSimpleSet);
cacheDefBasedOnSchema: BASED ON SCHEMA scopedIdentifier;
setOf: SET OF?;
cacheDefAsSimpleSet: AS VALUES typedLiteralSet;
cacheDefBody: AS cacheDefBodyStmts END;
cacheDefBodyStmts: ((cacheAttribsDefinition cacheKeyDef) | cacheSchemaDef)  cacheDataDef?;
cacheSchemaDef: SCHEMA DEFINITION? IS? Identifier;
cacheAttribsDefinition: ATTRIBUTES ARE? attribsListDef;
cacheKeyDef: CACHE ((KEY IS? identifierOrKW) | (KEYS ARE? identifierOrKW (COMMA identifierOrKW)+));
cacheDataDef: DATA IS OPEN_SQ_BRACE (literalSet COMMA?) + CLOSE_SQ_BRACE;

attribsListDef: identifierWithOptType (COMMA identifierWithOptType)*;

partitionCriteria: hashPartitionCriteria | rangePartitionCriteria;
hashPartitionCriteria: (PARTITION | PARTITIONED) IntegerLiteral WAY BY HASH OF identifierOrKW |
                       (PARTITION | PARTITIONED)  HASH OF identifierOrKW IN IntegerLiteral WAYS |
                       IntegerLiteral WAY HASH (PARTITION | PARTITIONED)  OF identifierOrKW;
rangePartitionCriteria: (PARTITION | PARTITIONED) INTO RANGES BASED ON Identifier WITH RANGES; // not complete..
dataSourceDef: (FROM dbTableDef | FROM functionCall);
cacheRefreshPolicy: REFRESH IT? ((FOR EVERY IntegerLiteral (SECS|MINS)) | (WHEN EVENT Identifier SIGNALLED));

// --- type definition ---
typeDefStmt: DEFINE TYPE Identifier AS attribDefList typeSerialiedFormatDef END;
attribDefList: attribDef (COMMA? attribDef)*;
attribDef: simpleAttribDef | complexAttribDef;
simpleAttribDef: (Identifier (IS|AS|COLON) baseType) attribConstraintDefs;
complexAttribDef: (arrayAttribDef | mapAttribDef | setAttribDef) attribConstraintDefs;
arrayAttribDef: (ARRAY OF?  (Identifier | primitiveType))| (ARRAY OPEN_SQ_BRACE (Identifier | primitiveType) CLOSE_SQ_BRACE) | (Identifier OPEN_SQ_BRACE IntegerLiteral? CLOSE_SQ_BRACE);
mapAttribDef: (MAP OF? Identifier (TO|COLON|Arrow) Identifier) | (MAP OPEN_SQ_BRACE Identifier (COMMA|COLON) Identifier CLOSE_SQ_BRACE);
setAttribDef: (SET OF? Identifier) | (SET OPEN_SQ_BRACE Identifier CLOSE_SQ_BRACE);
typeSerialiedFormatDef: SERIALIZED FORMAT? (IS | AS) (serializedFieldDefsWithSingleDelim | serializedFieldDefsWithDifferentDelim);
serializedFieldDefsWithSingleDelim: FIELDS OPEN_PAREN anySerializedFieldDef (COMMA anySerializedFieldDef)* CLOSE_PAREN WITH DELIMETER StringLiteral;
anySerializedFieldDef: serializedFieldDef | serailizedFieldDefWithBrace;
serailizedFieldDefWithBrace: OPEN_BRACE serializedFieldDef CLOSE_SQ_BRACE;
serializedFieldDef: (Identifier ((COLON | AS | IS) Identifier)?);
serializedFieldDefsWithDifferentDelim: anySerializedFieldDef (StringLiteral anySerializedFieldDef)*;
serializedFieldDefWithRegEx: OPEN_PAREN StringLiteral? anySerializedFieldDef StringLiteral? CLOSE_PAREN (STAR | PLUS | QUESTIONMARK)?;
serializedFieldDefWithRegExs: serializedFieldDefWithRegEx+;

// --- origin definition ---
originDef: DEFINE originDestType ORIGIN Identifier AS originPartDef? origStmts END;
destDef: DEFINE originDestType DESTINATION Identifier AS rejectedUse? (selectExprIDs|simpleSelectExprAsIDs)? destDeDupDef? destPartDef? llApiInfoItem* destStmts? END;   // todo: define proper destStmt & origStmt
originDestType: DL | EH | KAFKA | PS | JDBC | SFTP | ORACLE | MYSQL | PRESTO | SYNAPSE | HIVE | HDFS | FS | AZURE | ADLS2 | GCP | GCS | AWS | AWSS3 | UDP | POSTGRESQL | TERADATA |IMPALA | API | ENTITY | LLAPI | NULL;
// partition by svcType, epochMsToYYYYMMDDStr(evtTs) as tbl_dt
destPartDef: PARTITION BY ATTRIBUTES? exprAsIDs (WITH PATH exprAsID)?;
llApiInfoItem: API  (llApiMsgKey | llApiEventTimestamp | llApiSrcName);
llApiMsgKey: MESSAGE KEY IS identifierOrKW;
llApiEventTimestamp: EVENT TIMESTAMP IN? MILLI? SECS? IS identifierOrKW;
llApiSrcName: SOURCE NAME IS StringLiteral;
// save records in the folder "${envlz}/rejected/orders/"
// name the files with "orders-"
destDeDupDef: persistentDedupDef | nonpersistentDedupDef;
persistentDedupDef: ENABLE DEDUP (((BASED ON) | (OF TYPE)) dedupType)? WITH RETENTION (FOR|OF)? IntegerLiteral DAYS;
dedupType: ((LEVEL2 HASH BY expression)|(LEVEL2 TIME)) CLUSTERING;
nonpersistentDedupDef: ENABLE NONPERSISTENT DEDUP  WITH KEY '('  identifierList ')';

origStmts: simplifiedJsonConfig; /* | lszProcessStmts | queueProcessStmts | dbExtractStmts | simpleDbExtractStmt; */
originPartDef: PARTITION BY ATTRIBUTES? originPartExprDef ( COMMA  originPartExprDef)* ;
originPartExprDef: Identifier '=' anyExpression;
selectExprIDs: SELECT exprAsIDs;
rejectedUse: USE AS REJECTED (DATA | DESTINATION)? | USE THIS? DESTINATION? FOR REJECTED DATA?;
destStmts: simplifiedJsonConfig; /* | fsSaveStmts; */
cacheDestDef: DEFINE CACHE DESTINATION Identifier BASED ON CACHE? DEFINITION packageName? Identifier;
cachePopulateStmt: POPULATE CACHE DESTINATION? scopedIdentifier FROM (ORIGIN | SCHEMA) scopedIdentifier;
packageName: packageNamePrefix DOT;
packageNamePrefix: identifierOrKW (DOT identifierOrKW)*;
// --- LZ/local folder as input ---
/*
lszProcessStmts: (lzProcessStmt | moveCorruptFiles | archiveFiles)+;
lzProcessStmt: PROCESS CONTINUEOUSLY? FROM LANDING ZONE
           DIRECTORIES OPEN_PAREN StringLiteral (COMMA StringLiteral)* CLOSE_PAREN schemaAndFormat; // todo: check this | (FOLDER StringLiteral)
moveCorruptFiles: MOVE (CORRUPT|BAD|INVALID) FILES INTO DIRECTORY StringLiteral (AND criteriaToOrganize)?;
archiveFiles: ARCHIVE SOURCE FILES INTO DIRECTORY StringLiteral ( AND criteriaToOrganize)?;
criteriaToOrganize: ORGANIZE (THEM | THOSE? FILES)? INTO
                   ((AN? HIERARCHY (OF? DIRECTORIES)?) | (DIRECTORY HIERARCHY)) hierarchyCriteria;
hierarchyCriteria: BASED ON timeComponentList OF? FILE (MOD | MODIFIED | CREATED) DATE TIME? |
                   WITH path EXPRESSION StringLiteral BASED ON REGULAR EXPRESSION StringLiteral ON anyIdentifier | WITH path FROM functionCall;
timeComponent: (DATE | MONTH | YEAR | MONTH DAY | YEAR DAY | DAY | HOUR | MINUTE | MONTH HOUR);
timeComponentList: timeComponent | (timeComponent (COMMA timeComponent)+ (AND timeComponent)?) | (timeComponent AND timeComponent);

//      save records in the folder "${envlz}/rejected/orders/"
//      name the files with "orders-"

prefix: 'prefix' | 'Prefix' | 'PREFIX';

fsSaveStmts: (saveToFolder | nameTheFiles)+;
saveToFolder: SAVE DATA IN THE? DIRECTORY StringLiteral;
nameTheFiles: CREATE THE? FILES WITH prefix StringLiteral;
// --- Queue input ---
queueProcessStmts: queueProcessStmt+;
queueProcessStmt: PROCESS (CONTINUEOUSLY? | (EVERY IntegerLiteral ((MILLI? SECS)|MINUTES)))
                 FROM (KAFKA|GOOGLE? PUBSUB|AZURE? EVENTHUB) TOPIC connName COLON topicName
                 schemaAndFormat;

schemaAndFormat: (USING? SCHEMA Identifier) (WITH? (delimitedDef | (FORMAT JSON|XML|AVRO|(NETFLOW VER IntegerLiteral)))) |
                 (USING? SCHEMA Identifier) (AND FORMAT IS? (DELIMITED WITH StringLiteral)|JSON|XML|AVRO|(NETFLOW VER IntegerLiteral));
delimitedDef: COLUMN? DELIMETER IS? StringLiteral;

destStmt: ;
*/

/*
simpleDbExtractStmt: dbTableDef filterExpression? partitionCriteria?;

// --- DB extraction definitions ---
dbExtractStmts: (dbFullSnapShot | dbIncrSnapShot | dbDatedSnapShot | dbCondSnapShot) dbLogicalKeyStmt?;
dbFullSnapShot: SNAPSHOT FULLY dataSourceDef;
dbIncrSnapShot: SNAPSHOT INCREMENTAL dataSourceDef WITH INCREMENTAL KEY Identifier AND TYPE Identifier;
dbDatedSnapShot: SNAPSHOT DATED PARTITION dataSourceDef WITH Identifier AS DATE AND filterExpression;
dbCondSnapShot: SNAPSHOT FILTERED dataSourceDef filterExpression;
dbLogicalKeyStmt: LOGICAL (KEY|KEYS) (IS|ARE)? Identifier+;

topicName: Identifier;
*/
dbTableDef: dbSysType? (TABLE|VIEW|PROCEDURE) connName COLON (dbName COLON)? (schemaName COLON)? Identifier;
dbSysType: ORACLE | SQL SERVER | TERADATA | HIVE | MYSQL | POSTGRESQL|JDBC | IMPALA| PRESTO | SYNAPSE;
dbName: Identifier;
schemaName: Identifier;
connName: Identifier;

// --- dag def ---
dagDef: DEFINE DAG Identifier? AS flowControlDef exceptionHandlingDef END DAG?;
flowControlDef: DEFINE FLOW CONTROL AS pipelineStartAndEndDef dagStgStmt+ END (FLOW CONTROL)?;
pipelineStartAndEndDef: PIPELINE START AT Identifier AND ENDS AT Identifier;
exceptionHandlingDef: DEFINE EXCEPTION HANDLING AS exceptionStmts END (EXCEPTION MONITORING)?;
exceptionStmts: exceptionStmt*;
exceptionStmt: WHEN logicalExp THEN (dagSubStmt | dagIgnoreStmt);
dagIgnoreStmt: Arrow SysIdentifier;
dagStgStmt: (Identifier | OPEN_PAREN Identifier (COMMA? Identifier)+ CLOSE_PAREN) COLON (condDagStmts | dagSubStmts);
condDagStmts: condDagStmt+;
condDagStmt: IF logicalExp thenCondDagStmt elseCondDagStmt?;
thenCondDagStmt: THEN dagSubStmts;
elseCondDagStmt: ELSE (condDagStmt | dagSubStmts);
dagSubStmts: dagSubStmt+;
dagSubStmt: (Arrow Identifier);

// --- pipeline def details ---
// pipeLineSegDef: DEFINE PIPELINE SEGMENT Identifier (VERSION verName)? AS stageDef+ END (PIPELINE SEGMENT)?;
noStagePipeLineSegDef: DEFINE PIPELINE SEGMENT Identifier (VERSION verName)? AS REQUIRES argDefs stageStmt+ selectExprIDs END (PIPELINE SEGMENT)?;

eventPipeLine: DEFINE EVENT PIPELINE Identifier (VERSION verName)? AS stagesDef dagDef? END (EVENT PIPELINE)?;
dimPipeLine: DEFINE SCD2? DIMENSION PIPELINE Identifier  (VERSION verName)? AS stagesDef dagDef? END (DIMENSION PIPELINE)?;
cachePipeline: DEFINE CACHE PIPELINE Identifier (VERSION verName)? AS stagesDef dagDef? END (CACHE PIPELINE)?;

// --- stage stmt defs ---
stagesDef: DEFINE STAGES AS stageDef+ END STAGES?;
stageDef: originStmt | destStgStmt | (stageLabel stageStmt* END?);
stageStmt: (varAssignStmt | ifStgStmt | caseStgStmt | sendMsgStmt | validateStmt |
           functionCallStgStmt |
           processStmt | removeAttribStmt | renameAttribStmt | splitStmt| jsonExtractStmt | convertTypeStmt | loopStgStmt | branchToStgStmt | stopStmt | exitStgStmt |
           logicalKeysSCD2Stmt | trackingFldsSCD2Stmt | fldsToDetectChangesSCD2Stmt | applySCDStmt | entityCreateOrSelectStmt | entityCreateOrUpdStmt | selectStgStmt) stmtTerm;

originStmt: (ORIGIN Identifier COLON (GET | READ | PULL) FROM Identifier)|(ORIGINS Identifier COLON (GET | READ | PULL) FROM identifierList);
destStgStmt: DESTINATION Identifier COLON sendMsgStmt;
stageLabel: STAGE Identifier stgOfType? stgPreCond? COLON;
stgPreCond: (IF | WHEN) logicalExp;
stgOfType: OF? TYPE (SCD | SCD2);
exprAsIDs: exprAsID (COMMA exprAsID)*;
exprAsID: anyExpression (AS Identifier)?;
verName: StringLiteral;
stmtTerm: SEMICOLON?;
assignmentExpr: ((scopedIdentifier (COMMA scopedIdentifier)*) | (OPEN_PAREN scopedIdentifier (COMMA scopedIdentifier)+ CLOSE_PAREN)) assignmentExprRslt;
//assignmentExpr: scopedIdentifier assignmentExprRslt;
assignmentExprRslt: (IS | '=' | AS | INCRAssign | DECRAssign | MULTIPLYAssign | DIVIDEAssign) (entitySelectExpr | exprRslt);
// assignmentExpr: (Identifier (DOT Identifier)?) (IS | '=' | AS | INCRAssign | DECRAssign | MULTIPLYAssign | DIVIDEAssign) (entitySelectOrCreate | exprRslt);
exprRslt: (anyExpression | implicitFuncCall | jsonSingleAttrib);
implicitFuncCall: Identifier OF funcArgs;
validateStmt: (VALIDATE | ASSERT) Identifier AS logicalExp (COMMA logicalExp)*;
varAssignStmt: (LOCAL | TEMP) assignmentExpr | assignmentExpr;

processStmt: PROCESS SEGMENT? qualifiedId (WITH paramExprs)? (RETURNS exprAsIDs)?;
paramExprs: assignmentExpr (COMMA assignmentExpr)*?;
sendMsgStmt: (condSendMsgStmt (SEMICOLON? condSendMsgStmt)?) | (sendMsgSubStmt (SEMICOLON? sendMsgSubStmt)?)+;
condSendMsgStmt: IF logicalExp THEN (sendMsgSubStmt|condSendMsgStmt)+ elseCondSendMsgStmt?;
elseCondSendMsgStmt: END | (ELSE (sendMsgSubStmt|condSendMsgStmt)+ END);
sendMsgSubStmt: SEND exprAsIDs? TO DESTINATION? (Identifier | NULL);   // fix this:
selectStgStmt: simpleSelectExprAsIDs;
ifStgStmt: IF logicalExp thenStgStmt (END? | (elseStgStmt END)?);
thenStgStmt: THEN stageStmt+;
elseStgStmt: ELSE stageStmt+;
caseStgStmt: CASE whenThenStgStmt+ elseStgStmt? END;
whenThenStgStmt: WHEN logicalExp THEN stageStmt+;
removeAttribStmt: REMOVE ((ATTRIBUTE? identifierOrKW) | (ATTRIBUTES? identifierList));
renameAttribStmt: RENAME renameAttrib (COMMA renameAttrib)*;
renameAttrib: identifierOrKW TO identifierOrKW;
convertTypeStmt: convertIdentifier;
extendedEntityUpdStmtWhereCluase
  : parenLogicalExp                 // allows OR inside (...)
  | NOT? simplePred                 // single predicate, optionally negated
  ;
parenLogicalExp: OPEN_PAREN logicalExp CLOSE_PAREN;
simplePred
  : entityKeyCond
  | relationalExp
  | inExpression
  | inRangeExpression
  // | nullExpression
  | functionCall
  | Identifier
  // | SysIdentifier
  // | scopedIdentifier
  | BooleanLiteral
  ;

entityUpdHashPartitionCriteria : hashPartitionExprForm | hashPartitionWayForm;
hashPartitionExprForm: HASH PARTITION expression INTO IntegerLiteral PARTITIONS;
hashPartitionWayForm: IntegerLiteral WAY HASH (PARTITION | PARTITIONED) OF identifierOrKW;
topLvlEntityUpdStmt: UPDATE ENTITY scopedIdentifier FROM SCHEMA identifierOrKW entityUpdateAttribs (WHEN|WHERE) extendedEntityUpdStmtWhereCluase (AND extendedEntityUpdStmtWhereCluase)* entityUpdHashPartitionCriteria;
entityCreateOrUpdStmt: entityUpdate;
entityCreateOrSelectStmt: entityCreateOrSelect;
functionCallStgStmt: functionCall;
scopedIdentifier: identifierOrKW (DOT identifierOrKW)*;
// split <attribute> with separator <string> and create attributes v1@1:int,v2@2:float, v3@3:String
// create v1@1:int,v2@2:float, v3@3:String by splitting attribute <name> using ..
//
splitStmt: SPLIT expression USING (DELIMETER | REGEX) StringLiteral AND (CREATE|ASSIGN) (ATTRIBUTES | ATTRIBUTE)? splitIdList;
splitIdList: splitId (COMMA splitId)*;
splitId: Identifier((AT IntegerLiteral) | SysIdentifier)? (COLON baseType)?;

jsonSingleAttrib: JSON ATTRIBUTE (COLON baseType)? SysIdentifier jsonPath;
jsonExtractStmt: EXTRACT JSON jsonExtractAttribList FROM scopedIdentifier;
jsonExtractAttribList: (ATTRIBUTES (jsonExtractAttrib (COMMA jsonExtractAttrib)*)) | (ATTRIBUTE jsonExtractAttrib);
jsonExtractAttrib: identifierOrKW (COLON baseType)? (AT jsonPath);
jsonPath: jsonKey+;
jsonKey: SLASH (identifierOrKW | StringLiteral) jsonKeyIdx?;
jsonKeyIdx: (OPEN_SQ_BRACE (Identifier | IntegerLiteral) CLOSE_SQ_BRACE);

// convertAttribType: CONVERT TYPE OF (Identifier TO typeConvertDef);
loopStgStmt: LOOP loopLabel? loopStmt* (WHILE logicalExp)? END;
loopStmt: stageStmt|exitLoopStgStmt;
loopLabel: NAMED Identifier AS;
stopStmt: STOP (CURRENT EVENT | PIPELINE | STAGE)?;
exitStgStmt: EXIT STAGE;
exitLoopStgStmt: EXIT LOOP Identifier?;
branchToStgStmt: ((BRANCH TO STAGE) | (CHOOSE STAGE) | (ROUTE TO STAGE)) branchSelect+ END;
branchSelect: ((WHEN anyExpression THEN) | NO MATCH | ELSE)  ((TO | WITH)? STAGE) Identifier (COMMA Identifier)*;
applySCDStmt: APPLY (SCD2 | SCD) PROCESS;
logicalKeysSCD2Stmt: LOGICAL KEYS ARE Identifier (COMMA Identifier)*;
trackingFldsSCD2Stmt: TRACKING FIELDS ARE Identifier AND Identifier;
fldsToDetectChangesSCD2Stmt: (USE (ALL | identifierList) TO DETECT CHANGES) |
                             (DETECT CHANGES BASED ON ((ALL INPUT? FIELDS) | identifierList));
identifierList: identifierOrKW ((COMMA identifierOrKW)+ ((AND identifierOrKW) | (COMMA AND identifierOrKW))?) |
                identifierOrKW  | (identifierOrKW AND identifierOrKW);
identifierWithOptTypeList: (identifierWithOptType ((COMMA identifierWithOptType)+ ((AND identifierWithOptType) | (COMMA AND identifierWithOptType))?)) |
                           (identifierWithOptType AND identifierWithOptType) | (identifierWithOptType (COMMA identifierWithOptType)*);
primitiveType: INT | FLOAT | STRING | DOUBLE | LONG | BOOLEAN;
dateTimeType: /* TIME | DATE | */ TIMESTAMP;
identifier: Identifier | primitiveType | dateTimeType;
// --- external functions definitions ---
// The code between header tags gets replicated in every generated file - meant to be import statements
// The code between code tags will be placed in one code file - meant to put implementations
headerCodeStmt: HeaderCode;
codeStmt: EmbeddedCode;
enumDefStmt: ENUM identifierOrKW ((AS enumMemDefs COMMA? END) | (OPEN_BRACE enumMemDefs COMMA? CLOSE_BRACE));
enumMemDefs: enumMemDef (COMMA? enumMemDef)*;
enumMemDef: identifierOrKW ('=' anyExpression)?;

funcDeclStmt: DECLARE commonFuncDecl RETURNS typeUsage funcDescDef IMPLEMENTED AS? implSpec;
commonFuncDecl:  FUNCTION Identifier typeTmplDefGrps? (OPEN_PAREN argDefs? CLOSE_PAREN)?;
implSpec: DIRECT? (JAVA | SCALA | CPP | Python|DSL) FUNCTION? scopedIdentifier IN? PACKAGE packageNamePrefix;
typeTmplDefGrps: OPEN_SQ_BRACE (((OPEN_PAREN  oneTmplDefGrp CLOSE_PAREN) (COMMA (OPEN_PAREN  oneTmplDefGrp CLOSE_PAREN))*) | oneTmplDefGrp) CLOSE_SQ_BRACE;
oneTmplDefGrp: typeTmplDef (COMMA typeTmplDef)*;
typeTmplDef: Identifier COLON ( typeUsage ('|' typeUsage)*);
funcDescDef: DESCRIPTION COLON ((funcNameDescr | funcArgsDescr | funcRetDescr) SEMICOLON)+;
funcNameDescr: FUNCTION descrDef;
funcArgsDescr: ARGUMENTS COLON (argDescrDef ((COMMA|SEMICOLON) argDescrDef)*);
funcRetDescr: RETURNS descrDef;
argDescrDef: identifierOrKW '=' StringLiteral;
descrDef: COLON StringLiteral ((COMMA|SEMICOLON|'.') StringLiteral)*;
argDefs: argDef (COMMA argDef)*;
argDef: identifierOrKW COLON typeUsage;
typeUsage: ARRAY OPEN_SQ_BRACE baseType CLOSE_SQ_BRACE | baseType | SET OPEN_SQ_BRACE baseType OPEN_SQ_BRACE;
baseType: INT | FLOAT | DOUBLE | LONG | STRING | BOOLEAN | Identifier | scopedType;
scopedType: Identifier (DOT Identifier)+;

aliasStmt: ALIAS Identifier Identifier;
includeStmt: INCLUDE StringLiteral;

aggregateFunction: (simpleAggrFunc OF?) | countDistinct | distinctValues | CONSTOF | BIT_SET32 | BIT_SET64 | BIT_OR | LOG_OR;
countDistinct: COUNT DISTINCT OF?;
distinctValues: DISTINCT VALUES? OF?;
simpleAggrFunc: SUM | COUNT | MIN | MAX | AVG | STDDEV_POP_AGG;

recentOrFirstAggrExpr: recentFirstFunc OF? Identifier ((BASED ON) | (BY)) Identifier;
recentFirstFunc: RECENT | FIRST;

//filterExpression: WHERE (ALL | ANY) qualifiedIdList;
filterExpression: (WHERE|WHEN) logicalExp;
havingExpression: HAVING logicalExp;
orderByList: ORDER BY orderByItem (COMMA orderByItem)*;
orderByItem: expression (ASC | DESC);
groupByList: GROUP BY expression (COMMA expression)*;
qualifiedId: Identifier DOT Identifier;
inExpressionSet: OPEN_PAREN expression  (COMMA expression)+ CLOSE_PAREN;
simpleSelectDefaultValue: literal; // (literal | identifierOrKW);
simpleSelectDefault: DEFAULT (simpleSelectDefaultValue (COMMA simpleSelectDefaultValue)*);
simpleSelect: SELECT ((anyExpression (COMMA anyExpression)*) | (CACHE OBJECT)) FROM anyIdentifier filterExpression? simpleSelectDefault?;
// simpleSelectWithDefault: simpleSelect simpleSelectDefault?;
simpleSelectExprAsIDs: SELECT exprAsIDs FROM ENTITY? anyIdentifier filterExpression?;
selectOrderedTopN: SELECT TOP IntegerLiteral expressionList FROM anyIdentifier filterExpression? orderByList?;
selectAggregateTopN: SELECT (TOP IntegerLiteral)? aggregateExprList FROM Identifier filterExpression? groupByList? orderByList?;

aggregateExprList: aggregateExpr ((COMMA | SEMICOLON) aggregateExpr)*;
aggregateExpr: topSelectExpr | (aggregateFuncExpr aggrTimeWindow? filterExpression?);
topSelectExpr: TOP IntegerLiteral? (exprAsIDs | (OPEN_PAREN exprAsIDs CLOSE_PAREN)) FROM selectGrpByAggrExpr orderByList?;
aggregateFuncExpr: ((aggregateFunction (expression | (OPEN_PAREN (expressionList | STAR) CLOSE_PAREN) | STAR)) | recentOrFirstAggrExpr);

// for lazy expressions which go against table/collection, aggrTimeWindow doesn't make sense, so check needs to be performed during validation
selectGrpByAggrExpr: OPEN_PAREN ((selectExprs | (OPEN_PAREN selectExprs CLOSE_PAREN))  aggrTimeWindow? filterExpression? (GROUP BY | PER) identifierOrKW) havingExpression? CLOSE_PAREN;
selectExprs: idOrFuncExprAsID(COMMA idOrFuncExprAsID)*;
idOrFuncExprAsID: identifierOrKW | (aggregateFuncExprAsID aggrTimeWindow?);
aggregateFuncExprAsID: aggregateFuncExpr AS identifierOrKW;
aggrTimeWindow: inLastTimeUnits | sinceTimePeriod | fromTimePeriod;
inLastTimeUnits: IN LAST IntegerLiteral tuType;
tuType: DAYS | HOUR | DAY | MINS | MIN | WEEK | WEEKS | MONTH | MONTHS;
sinceTimePeriod: SINCE (LAST IntegerLiteral? Identifier) | (BEGINNING OF Identifier);
fromTimePeriod: FROM LAST Identifier;

ifExpr: ifExpr2 | ifExpr1 | ifExpr4 | ifExpr3;
ifExpr1: IF logicalExp thenLogicalExp elseLogicalExp;
ifExpr2: IF logicalExp thenLogicalExp ELSE (ifExpr2 | ifExpr1);
ifExpr3: IF logicalExp thenExpr elseExpr;
ifExpr4: IF logicalExp thenExpr ELSE (ifExpr4 | ifExpr3);
caseExpr: CASE whenThenExpr+ elseExpr? END;
whenThenExpr: WHEN logicalExp THEN anyExpression;
thenLogicalExp: THEN logicalExp;
elseLogicalExp: ELSE logicalExp;
thenExpr: THEN expression;
elseExpr: ELSE expression;

logicalExp:
    Identifier
    | SysIdentifier
    | scopedIdentifier
    | NOT logicalExp
    | OPEN_PAREN logicalExp CLOSE_PAREN
    | functionCall
    | logicalExp AND logicalExp
    | logicalExp OR logicalExp
    | inExpression
    | inRangeExpression
    | relationalExp
    | nullExpression
    | BooleanLiteral;

inExpression: (expression | (OPEN_PAREN expressionList CLOSE_PAREN)) NOT? IN (literalSet | inExpressionSet | anyIdentifier);
inRangeExpression: expression NOT? BETWEEN expression AND expression;
nullExpression: expression IS NOT? NULL;
relationalExp: expression EQ expression
    | expression '=' expression
    | expression NEQ expression
    | expression LT expression
    | expression LTE expression
    | expression GT expression
    | expression GTE expression
    | expression IS BooleanLiteral;

anyExpression: makeStrExpr | expression | logicalExp;
expressionList: anyExpression (COMMA anyExpression)*;
expression: functionCall |
            hashExpr |
            ifExpr |
            caseExpr |
            castExpr |
            envVar |
//          selectExpression |
            MINUS expression |
            expression (STAR | SLASH) expression |
            expression (PLUS | MINUS) expression |
            expression MODOp expression |
            OPEN_PAREN expression CLOSE_PAREN |
            StringLiteral |
            scopedIdentifier |
            SysIdentifier |
            EnvKeyIdentifier |
            IntegerLiteral |
            IntegerLiteralLong |
            FloatingPointLiteral |
            CharacterLiteral |
            NULL;

hashExpr: HASH hashType? OF expressionList;
hashType: IntegerLiteral | StringLiteral;                         // need to define valid hash types built into system

envVar: envVarDef | OPEN_PAREN envVarDef CLOSE_PAREN  (COLON Identifier)?;
envVarDef: (PIPELINE SESSION | ENVIRONMENT) VAR StringLiteral;

// cast(expr to float), convert expr to float, expr cast to float
castExpr: castExpr1 | castExpr2;
castExpr1: (CONVERT|CAST) (OPEN_PAREN expression TO typeConvertDef CLOSE_PAREN);
castExpr2: (CONVERT|CAST) expression TO typeConvertDef;
makeStrExpr: MKSTRING OPEN_PAREN StringLiteral COMMA expression (COMMA expression)* CLOSE_PAREN;
convertIdentifier: (CONVERT|CAST) Identifier TO typeConvertDef;
// convertTypeCommon: (((CONVERT|CAST) expression TYPE? TO) | (Identifier (CAST|CONVERTED) TO)) typeConvertDef;
typeConvertDef: baseType WITH? (FORMAT StringLiteral)?;

functionCall: (FuncIdentifier | Identifier | scopedIdentifier | commonKeyWords) (OPEN_PAREN funcArgs? CLOSE_PAREN) | FuncIdentifier;

commonKeyWords: ADLS | ADLS2 | AGGREGATION | ALIAS | ALL | ALLOW | AND | API | APPLY | ARCHIVE | ARE | ARGUMENTS | ARRAY | AS | ASC | ASSERT | AT | ATTRIBUTE |
                ATTRIBUTES | AVG | AZURE | BASE | BASED | BETWEEN | BLOBSTORAGE | BOOLEAN | BRANCH | BROKER | BUFFER | BY |
                CACHE | CASE | CAST | CHANGE | CHANGES | CHOOSE | CLASS | CLIENT | CONFIG | CONNECTION | CONSTOF | CONSTRAINT | CONTAIN | CONTROL |
                CONVERT | COUNT | CREATE | CREATED | CURRENT | DAG | DATA | DATE | DATES | DAY | DAYS | DB | DECLARE | DEDUP | DEFINE | DELIMETER | DESC |
                DESTINATION | DETECT | DIMENSION | DIRECT | DISTINCT | DO | DOUBLE | DSL | DURING | EH | ELSE | END | ENDS | ENTITY | ENVIRONMENT |
                EQUALS | EVENT | EVERY | EVERYDAY | EVERYWEEK | EXCEPTION | EXIT | EXTEND | FIELDS | FILTERED | FIRST | FLOAT | FLOW | FOR | FORMAT | FRIDAY |
                FROM | FS | FUNCTION | GET | GROUP | GS | HANDLING | HASH | HDFS | HIVE | HOUR | HOURLY | IF | IMPALA | IMPLEMENTED | IMPORT | IN |
                INCLUDE | INPUT | INT | INTEGRATION | INTO | IS | IT | JAVA | JDBC | JOB | JSON | KAFKA | KEY | KEYS | LAST | LAG | LAZY | LEAD | LLAPI | LOCAL | LOG_OR |
                LOGICAL | LONG | LOOP | MAP | MATCH | MAX | MAXIMUM | MESSAGE | MILLI | MIN | MINS | MINUTES | MONDAY | MONITORING | MONTH |
                MONTHS | MYSQL | NAME | NAMED | NO | NOT | OBJECT | OF | ON | OPTIMIZE | OR | ORACLE | ORDER | ORIGIN | ORIGINS | PACKAGE | PARTITION | PARTITIONED |
                PATH | PATHS | PIPELINE | POPULATE | POSTGRESQL | PRESTO | PRIMARY | PROCEDURE | PROCESS | PS | PULL | Python | QUEUE | RANGES | READ |
                RECENT | REFRESH | REJECTED | REMOVE | RENAME | REQUIRES | RESULT | RETAINED | RETURN | RETURNS | ROUTE | S3 | SATURDAY | SCALA | SCD | SCD2 |
                SCHEDULE | SECS | SEGMENT | SELECT | SEND | SERIALIZED | SERVER | SET | SFTP | SIGNALLED | SOURCE | SQL | STAGE | STAGES | STDDEV_POP_AGG |
                START | STOP | STRING | SUM | SUNDAY | SYNAPSE | TABLE | TEMP | TERADATA | THEN | THIS | THURSDAY | TIME | TIMESTAMP | TO | TOP | TRACKING |
                TUESDAY | TYPE | UDP | UNIQUE | UPDATE | URL | USE | USING | VALIDATE | VALUES | VERSION | VIEW | WAY | WAYS | WEDNESDAY | WHEN | WHERE | WHILE | WITH |
                ADDITIONAL | ALLOW | AN | ANY | ARCHIVE | AUTHENTICATION | AVRO | BAD | BLOCK | BROKER | BUFFER | CHANGE | CLIENT |
                COLUMN | CONCURRENT | CONNECT | CONTAIN | CONTAINER | CONTINUE | CONTINUEOUSLY | CONVERTED | CORRUPT | CREATED | DAILY | DATABASE | DATED |
                DATES | DELIMITED | DIRECTORIES | DIRECTORY | DIRS | ENVIRONMENTS | EVENTHUB | EXCLUDE | EXPRESSION |
                FEATURE | FILE | FILES | FOLDER | FOLDERS | FULL | FULLY | GOOGLE | HIERARCHY | HOSTS | INCR | INCREMENTAL | INDEXED | INSIDE | INVALID | KB | KERBEROS |
                KEYTAB | LANDING | LANGUAGE | MAXIMUM | MB | MESSAGES | MINUTE | MOD | MODIFIED | MOVE | NAMES | NETFLOW | NUMBER | ORGANIZE | OUTSTANDING |
                OVER | OVERRIDE | PATHS | PORT | PRINCIPLE | PRIVATE | PROFILE | RANGE | REFERENCE | REGULAR | REJECT | REPLACE | RESULT | RETURN | SAVE | SEQUENCE | SIZE |
                SNAPSHOT | STORE | SUB | THAT | THE | THEM | THOSE | TOPIC | TYPES | USER | VALUE | VER | WINDOW | XML | YEAR | YEARS | ZONE |
                DEFINITION | RANK | ROW_NUMBER | PREFIX | DIRMASK | DIRPREFIX | DIRSUFFIX | ENUM | FILEMASK | PREFIX | TASK | MAXFILESIZE | AM | PM | HEADER
                | NONPERSISTENT | DESCRIPTION | INFO | JOIN | INNER | LEFT;

identifierOrKW: commonKeyWords | Identifier;
identifierWithPercentdOrKW: identifierOrKW | IdentifierWithPercentd;
funcArgs: argument (COMMA argument)*;
inpArgDef: (Identifier EQUALS (anyExpression | literal));
argument: /* (Identifier EQUALS)? */ (anyExpression | literal);
literal: MINUS? IntegerLiteral | MINUS? IntegerLiteralLong | MINUS? FloatingPointLiteral | BooleanLiteral |
                CharacterLiteral | StringLiteral;

longLiteral:  MINUS? IntegerLiteralLong;
intLiteral:   MINUS? IntegerLiteral;
floatLiteral: MINUS? FloatingPointLiteral;

typedLiteralSet: longLiteralSet | floatLiteralSet | boolLiteralSet | charLiteralSet | strLiteralSet;
longLiteralSet:   OPEN_PAREN longLiteral (COMMA longLiteral)* CLOSE_PAREN;
floatLiteralSet:  OPEN_PAREN floatLiteral (COMMA floatLiteral)* CLOSE_PAREN;
boolLiteralSet:   OPEN_PAREN BooleanLiteral (COMMA BooleanLiteral)* CLOSE_PAREN;
charLiteralSet:   OPEN_PAREN CharacterLiteral (COMMA CharacterLiteral)* CLOSE_PAREN;
strLiteralSet:    OPEN_PAREN StringLiteral (COMMA StringLiteral)* CLOSE_PAREN;
literalSet:       OPEN_PAREN literal (COMMA literal)* CLOSE_PAREN;
identifierWithOptType: identifierOrKW ((COLON | OF TYPE | AS) (identifier | arrayAttribDef))?;
identifierOrKwWithOptType: identifierOrKW ((COLON | OF TYPE | AS) identifier)?;
anyIdentifier: SysIdentifier | EnvKeyIdentifier | Identifier | scopedIdentifier;
sizeUnits: KiloBytes|MegaBytes|GigaBytes|Bytes;
