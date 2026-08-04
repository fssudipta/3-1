.MODEL SMALL
.STACK 100H
.DATA
    ARR DW 1,3,5,2,9,2,3,14
    SIZE EQU 8
    SPACE DB ' $'

.CODE
MAIN PROC
    
    MOV AX, @DATA
    MOV DS, AX
    
    LEA SI, ARR
    MOV AX, SIZE
    
    MOV BX, 2
    MUL BX
    SUB AX, 2
    LEA DI, ARR
    ADD DI, AX
    
    MOV CX, SIZE / 2
REV_LOOP:
    MOV AX, [SI]
    MOV BX, [DI]
    MOV [SI], BX
    MOV [DI], AX
    
    ADD SI, 2
    SUB DI, 2
    
    LOOP REV_LOOP
    
    LEA SI, ARR
    MOV CX, SIZE
    
PRINT_LOOP:
    MOV AX, [SI]
    CALL PRINT_NUM
    
    LEA DX, SPACE
    MOV AH, 9
    INT 21H
    
    ADD SI, 2
    LOOP PRINT_LOOP
    
    MOV AH, 4CH
    INT 21H
MAIN ENDP

PRINT_NUM PROC
    MOV BL, 10
    DIV BL                ; AL = Quotient (tens), AH = Remainder (ones)
    
    MOV CH, AH            ; FIX: Preserve ones digit (AH) in CH!
    
    CMP AL, 0
    JE P_ONES             ; Skip tens digit if quotient is 0
    
    ; Print Tens Digit
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    
P_ONES:
    ; Print Ones Digit
    MOV AL, CH            ; Retrieve saved ones digit from CH
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    RET
PRINT_NUM ENDP

END MAIN