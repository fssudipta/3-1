.MODEL SMALL
.STACK 100H
.DATA
    STR DB 'fatimasadsudipta', '$'
    MSG1 DB 'vowel count: $'
    MSG2 DB 13, 10, 'Consonant count: $'
.CODE

MAIN PROC
    MOV AX, @DATA
    MOV DS, AX
    
    LEA SI, STR
    MOV BL, 0
    MOV BH, 0
    
LOOP_STR:
    MOV AL, [SI]
    CMP AL, '$'
    JE END_LOOP
    
    CMP AL, 'a'
    JE IS_VOWEL
    CMP AL, 'e'
    JE IS_VOWEL
    CMP AL, 'i'
    JE IS_VOWEL 
    CMP AL, 'o'
    JE IS_VOWEL
    CMP AL, 'u'
    JE IS_VOWEL 
    
    INC BH
    JMP NEXT_CHAR
    
IS_VOWEL: 
    INC BL
NEXT_CHAR:
    INC SI
    JMP LOOP_STR
    
END_LOOP:
    LEA DX, MSG1
    MOV AH, 9
    INT 21H
    MOV AL, BL
    CALL PRINT_NUM
    
    LEA DX, MSG2
    MOV AH, 9
    INT 21H  
    MOV AL, BH
    CALL PRINT_NUM
    
    MOV AH, 4CH
    INT 21H
    
MAIN ENDP

PRINT_NUM PROC
    MOV AH, 0
    MOV CL, 10
    DIV CL
    CMP AL, 0
    JE PRINT_ONES
    
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    
PRINT_ONES:
    MOV AL, AH
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    RET
PRINT_NUM ENDP

END MAIN
    