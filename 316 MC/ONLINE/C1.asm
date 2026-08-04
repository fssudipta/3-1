.MODEL SMALL
.STACK 100H
.DATA
.CODE
MAIN PROC
    
    MOV AX, @DATA
    MOV DS, AX
    MOV BX, 0   ;move multi digit number into BX           
    
READ_NUM:
    MOV AH, 1   ; read a single character
    INT 21H
    CMP AL, 13  ; read enter and cr
    JE DONE_READ
    CMP AL, 10
    JE DONE_READ
    SUB AL, 30H ; jai read korsi oitake number e nibo
    
    MOV AH, 0
    PUSH AX     ; stack e main number store krlm
    MOV AX, BX
    MOV CX, 10  ; multiply korte lagbe
    MUL CX      ; ax=cx*ax
    MOV BX, AX
    POP AX
    ADD BX, AX
    JMP READ_NUM
    
DONE_READ:
    MOV AH, 2
    MOV DL, 13  ; print newline and carriage
    INT 21H
    MOV DL, 10
    INT 21H 
    
    MOV AX, BX
    CALL SUM_DIGITS ;result returned in AX
    
    CALL PRINT_NUM
    
    MOV AH,4CH
    INT 21H
MAIN ENDP

SUM_DIGITS PROC
    CMP AX, 10
    JL BASE_CASE
    ;sum = (N%10) + sum_digits(N/10)
    MOV DX, 0
    MOV CX, 10
    DIV CX
    PUSH DX
    CALL SUM_DIGITS
    POP DX
    ADD AX, DX
    RET   
    
BASE_CASE:
    RET
SUM_DIGITS ENDP

PRINT_NUM PROC
    
    CMP AX, 10
    JE PRINT_ONE
    
    MOV BL, 10
    DIV BL
    ADD AL, 30H
    PUSH AX
    MOV DL, AL
    MOV AH, 2
    INT 21H
    POP AX
    MOV DL, AH
    ADD DL, 30H
    MOV AH, 2
    INT 21H
    RET 
    
PRINT_ONE:
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    RET
PRINT_NUM ENDP

END MAIN