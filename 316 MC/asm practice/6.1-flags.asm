.MODEL SMALL
.STACK 100H
.DATA

.CODE 

MAIN PROC
    
    MOV AX, 0FFFFH    ; 65,535 (max unsigned 16-bit number)
    MOV BX, 01H       ; 1
    ADD AX, BX        ; trying to overflow, as a result AX becomes 0
    ; CF is set 1
    
    MOV AX, 01
    MOV BX, 02
    SUB AX, BX        ; AX becomes FFFFH
    ; both sign flag and carry flag are set
    
    
    ;signed overflow
    MOV AX, 07FFFH    ; max pos signed num
    MOV BX, 07FFFH
    ADD AX, BX        ; OF is set
    
    
    ; interrupt to exit
    MOV AH, 4CH
    INT 21H
    
MAIN ENDP
END MAIN