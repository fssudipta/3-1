.MODEL SMALL
.STACK 100H
.DATA
    MSG_CARRY DB 'unsigned overflow(carry) detected!$', 0
    MSG_OVER DB 'signed overflow detected!$', 0

.CODE

MAIN PROC
    MOV AX, @DATA
    MOV DS, AX
    
    ; test 1: unsigned overflow
    MOV AX, 0FFFFH
    MOV BX, 01H
    ADD AX, BX
    
    JC PRINT_CARRY   ;jump to this fn if cf is set
    
    ; test 2: signed overflow
    MOV AX, 07FFFH
    MOV BX, 07FFFH 
    ADD AX, BX
    
    JO PRINT_OVER
    JMP EXIT
    
PRINT_CARRY:
    MOV DX, OFFSET MSG_CARRY
    MOV AH, 09H
    INT 21H
    JMP EXIT
    
PRINT_OVER:
    MOV DX, OFFSET MSG_OVER
    MOV AH, 09H
    INT 21H

EXIT:
    MOV AH, 4CH
    INT 21H

MAIN ENDP
END MAIN