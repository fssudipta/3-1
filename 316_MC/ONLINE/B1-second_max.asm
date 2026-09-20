.MODEL SMALL
.STACK 100H
.DATA

    ARR DB 1,3,10,12,4,6,2,9,7,11
    MAX1 DB 0
    MAX2 DB 0
.CODE

MAIN PROC
    
    MOV AX, @DATA
    MOV DS, AX
    
    LEA SI, ARR
    MOV CX, 10
    
LOOP_ARR:
    MOV AL, [SI]
    
    CMP AL, MAX1
    JG UPDATE_MAX1
    
    CMP AL, MAX2
    JG UPDATE_MAX2
    
UPDATE_MAX1:
    MOV AL, MAX1
    MOV MAX2, AL
    MOV AL, [SI]
    MOV MAX1, AL
    JMP NEXT_ELEM
    
UPDATE_MAX2:
    MOV AL, [SI]
    MOV MAX2, AL
    
NEXT_ELEM:
    INC SI
    LOOP LOOP_ARR
    
    MOV AL, MAX2
    CMP AL, 10
    JL PRINT_ONE
    
    MOV DL, '1'
    
    MOV AH, 2
    INT 21H
    SUB AL,10
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    JMP EXIT
    
PRINT_ONE:
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    
EXIT:
    MOV AH, 4CH
    INT 21H
    
MAIN ENDP

END MAIN