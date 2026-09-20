.MODEL SMALL
.STACK 100H
.DATA 
;code to move

.CODE
MAIN PROC
    MOV AX, 1
    MOV BX, 2H
    MOV AX, BX
    
    ;interrupt to exit, in DOS it means to terminate the program
    MOV AH, 4CH
    INT 21H
MAIN ENDP
END MAIN