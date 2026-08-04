.MODEL SMALL
.STACK 100H
.DATA
    ARR DB 10 DUP(?)
    N   DB ?

.CODE
MAIN PROC
    
    MOV AX, @DATA
    MOV DS, AX
    
    CALL READ_DIGIT
    MOV N, AL
    MOV CL, AL
    MOV CH, 0
    
    LEA SI, ARR
    
READ_ARR:
    CALL READ_DIGIT
    MOV [SI], AL
    INC SI
    LOOP READ_ARR
    
    CALL READ_DIGIT
    MOV BL, AL
    
    MOV CL, N
    MOV CH, 0
    MOV DL, 0
    LEA SI, ARR
    
COUNT_LOOP:
    MOV AL, [SI]
    CMP AL, BL
    JNE NO_MATCH
    INC DL
NO_MATCH:
    INC SI
    LOOP COUNT_LOOP
    
    MOV AL, DL
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    
    MOV AH, 4CH
    INT 21H
    
MAIN ENDP

READ_DIGIT PROC
    RD:
    MOV AH, 1
    INT 21H
    CMP AL, ' '
    JE RD
    CMP AL, 13
    JE RD
    CMP AL, 10
    JE RD
    SUB AL, 30H
    RET
READ_DIGIT ENDP

END MAIN