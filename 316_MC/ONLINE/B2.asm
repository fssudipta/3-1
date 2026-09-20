.MODEL SMALL
.STACK 100H
.DATA
    N DB ?
.CODE
MAIN PROC
    MOV AX, @DATA
    MOV DS, AX

    ; Read N
    MOV AH, 1
    INT 21H
    SUB AL, 30H
    MOV N, AL

    ; Newline after input
    CALL NEWLINE

    ; Outer loop: row i from 1 to N
    MOV BL, 1
ROW_LOOP:
    CMP BL, N
    JG END_ROWS

    TEST BL, 1
    JZ EVEN_ROW

    ; --- ODD ROW: odd pos = digit, even pos = * ---
    MOV CL, BL
    MOV CH, 0
    MOV DL, 1           ; position j
ODD_CHAR:
    TEST DL, 1
    JZ ODD_STAR
    ; print digit j
    MOV AL, DL
    ADD AL, 30H
    PUSH CX
    PUSH DX
    PUSH BX
    MOV DL, AL
    MOV AH, 2
    INT 21H
    POP BX
    POP DX
    POP CX
    JMP ODD_NEXT
ODD_STAR:
    PUSH CX
    PUSH DX
    PUSH BX
    MOV DL, '*'
    MOV AH, 2
    INT 21H
    POP BX
    POP DX
    POP CX
ODD_NEXT:
    INC DL
    CMP DL, CL
    JLE ODD_CHAR
    JMP ROW_DONE

    ; --- EVEN ROW: odd pos = *, even pos = digit ---
EVEN_ROW:
    MOV CL, BL
    MOV CH, 0
    MOV DL, 1
EVEN_CHAR:
    TEST DL, 1
    JNZ EVEN_STAR
    MOV AL, DL
    ADD AL, 30H
    PUSH CX
    PUSH DX
    PUSH BX
    MOV DL, AL
    MOV AH, 2
    INT 21H
    POP BX
    POP DX
    POP CX
    JMP EVEN_NEXT
EVEN_STAR:
    PUSH CX
    PUSH DX
    PUSH BX
    MOV DL, '*'
    MOV AH, 2
    INT 21H
    POP BX
    POP DX
    POP CX
EVEN_NEXT:
    INC DL
    CMP DL, CL
    JLE EVEN_CHAR

ROW_DONE:
    CALL NEWLINE
    INC BL
    JMP ROW_LOOP

END_ROWS:
    MOV AH, 4CH
    INT 21H
MAIN ENDP

NEWLINE PROC
    MOV AH, 2
    MOV DL, 13
    INT 21H
    MOV DL, 10
    INT 21H
    RET
NEWLINE ENDP

END MAIN