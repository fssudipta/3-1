.MODEL SMALL
.STACK 100H
.DATA
.CODE
MAIN PROC
    MOV AX, @DATA
    MOV DS, AX
    
    MOV AH, 1
    INT 21H
    SUB AL, 30H
    
    CALL FIB
    
    ADD AL, 30H
    MOV DL, AL
    MOV AH, 2
    INT 21H
    
    MOV AH, 4CH
    INT 21H
MAIN ENDP

FIB PROC
    CMP AL, 2
    JLE FIB_BASE       ; Base case: N <= 2 returns 1

    ; --- Calculate Fib(N - 1) ---
    PUSH AX            ; Preserve current N on stack
    DEC AL             ; AL = N - 1
    CALL FIB           ; AX now holds Fib(N - 1)
    MOV BL, AL         ; Store Fib(N - 1) in BL
    POP AX             ; Restore original N into AL

    ; --- Calculate Fib(N - 2) ---
    PUSH BX            ; Save Fib(N - 1) onto stack (protects it from sub-calls)
    SUB AL, 2          ; AL = N - 2
    CALL FIB           ; AL now holds Fib(N - 2)
    POP BX             ; Restore Fib(N - 1) into BL

    ; --- Combine Results ---
    ADD AL, BL         ; AL = Fib(N - 2) + Fib(N - 1)
    RET

FIB_BASE:
    MOV AL, 1
    RET
FIB ENDP

END MAIN