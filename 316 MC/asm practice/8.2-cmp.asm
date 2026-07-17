.MODEL SMALL
.STACK 100H
.DATA
.CODE

MAIN PROC
    MOV CX, 0
    MOV AX, 2
    ; IF AX == 2
    CMP AX, 2
    JNE CHECK_GREATER
    
    ; if we reach here AX==2
    MOV CX, 10
    JMP END_IF
    
CHECK_GREATER:
    ; if AX>5
    CMP AX, 5
    JLE CHECK_LOWER
    
    ; if we reach here, AX>5
    MOV CX, 20
    JMP END_IF
    
CHECK_LOWER:
    ;if AX<1
    CMP AX, 1
    JGE END_IF
    
    ; if we reach here, AX<1
    MOV CX, 30     
    
END_IF:
    ; atp, CX will be 10, 20, 30 or 0
    ; interrupt to exit
    
    MOV AH, 4CH
    INT 21H     
    
MAIN ENDP
END MAIN