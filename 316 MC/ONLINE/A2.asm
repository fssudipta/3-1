.MODEL SMALL
.STACK 100H
.DATA
    ARR DB 10 DUP(?)
    N   DB ?
.CODE
MAIN PROC
    
    MOV AX, @DATA
    MOV DS, AX
    
    ;read size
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
    
    MOV CL, N
    MOV CH, 0
    DEC CX
    MOV BL, 0
    
OUTER:
    CMP BL, CL
    JGE SORT_DONE
    
    MOV DL, N
    MOV DH, 0
    MOV AL, BL
    MOV AH, 0
    SUB DX, AX         ;dx=n-i
    DEC DX             ;dx=n-i-1
    
    LEA SI, ARR
    MOV DI, 0          ;j=0
    
INNER:
    CMP DI, DX
    JGE INNER_DONE
    
    MOV AL, [SI+DI]
    MOV AH, [SI+DI+1]
    CMP AL, AH
    JLE NO_SWAP
    
    ;swap
    MOV [SI+DI], AH
    MOV [SI+DI+1], AL
    
NO_SWAP:
    INC DI
    JMP INNER
    
INNER_DONE:
    INC BL
    JMP OUTER
    
SORT_DONE:
    MOV CL, N
    MOV CH, 0
    LEA SI, ARR
    
PRINT_LOOP:
    MOV DL, [SI]
    ADD DL, 30H
    MOV AH, 2
    INT 21H
    INC SI
    LOOP PRINT_LOOP
    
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