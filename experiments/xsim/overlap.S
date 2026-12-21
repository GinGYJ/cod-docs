# 64 x 8 x 16, all inputs one. C must contain 512 copies of 16.
.section .text.start,"ax"
.global _start
.macro dma base, offset, stride, local_row, rows, op
    la t0, \base
    addi t0,t0,\offset
    sw t0,0x20(s0)
    li t0,\stride
    sw t0,0x24(s0)
    li t0,\local_row
    sw t0,0x28(s0)
    li t0,\rows
    sw t0,0x2c(s0)
    li t0,\op
    sw t0,0x30(s0)
.endm
.macro compute arow, brow, command
    li t0,\arow
    sw t0,8(s0)
    li t0,\brow
    sw t0,12(s0)
    li t0,1
    sw t0,0(s0)
    li t0,\command
    sw t0,0(s0)
.endm
_start:
    li s0,0x20000000
    li t0,63
    sw t0,20(s0)
    dma A,0,16,0,64,1
    dma B,0,8,0,8,2
    sw zero,0x40(s0)
    dma A,8,16,128,64,1
    dma B,64,8,64,8,2
    compute 0,0,2
    sw zero,0x40(s0)
    compute 128,64,6
    sw zero,0x40(s0)
    la s1,C
    lw t2,0(s1)
    bnez t2,fail
    dma C,0,32,0,64,3
    lw t2,0x1c(s0)
    bnez t2,fail
    li t1,512
    li t3,16
verify:
    lw t2,0(s1)
    bne t2,t3,fail
    addi s1,s1,4
    addi t1,t1,-1
    bnez t1,verify
    li t0,80
    j send
fail:
    li t0,70
send:
    li t1,0x10000000
    sb t0,0(t1)
    j .
.section .data
.balign 16
A: .fill 1024,1,1
B: .fill 128,1,1
C: .space 2048
