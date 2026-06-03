#include <STC15F2K60S2.H>
#include <intrins.h>
#include <stdio.h>
#include <string.h>

#define FOSC 12000000UL
#define BAUD 9600

/* 锁存器控制宏 */
#define Y4C(x){P0 = x ;P2 = P2 & 0x1f | 0x80; P2 &= 0x1f;}
#define Y5C(x){P0 = x ;P2 = P2 & 0x1f | 0xa0; P2 &= 0x1f;}
#define Y6C(x){P0 = x ;P2 = P2 & 0x1f | 0xc0; P2 &= 0x1f;}
#define Y7C(x){P0 = x ;P2 = P2 & 0x1f | 0xe0; P2 &= 0x1f;}

/* DS18B20 引脚 */
sbit DQ  = P1^4;

#include "BSP/onewire.c"
#include "Driver/iic.c"

/* 数码管段码表 */
code unsigned char Seg_Table[] = {0xC0, 0xF9, 0xA4, 0xB0, 0x99, 0x92, 0x82, 0xF8,
								0x80, 0x90, 0x88, 0x83, 0xC6, 0xA1, 0x86, 0x8E};

/* 数码管显示缓冲 */
unsigned char Nixie_Value[] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff};

/* 数据变量 */
unsigned char led_state = 0xff;
unsigned char realy_state = 0x00;

/* 标志变量 */
unsigned char flag_ui = 0;

/* 定时计数器 */
unsigned char cnt_nixie = 10;
unsigned char cnt_key = 5;
unsigned int  cnt_sample = 0;     /* 1ms 中断累加，到 30000 时采集一次 */

/* -------- UART -------- */
void UART_Init()		//9600bps@12.000MHz
{
    SCON  = 0x50;		/* 8位数据，可变波特率 */
    AUXR &= 0xBF;		/* T1 12T 模式 */
    AUXR &= 0xFE;		/* 串口1选择T1为波特率发生器 */
    TMOD &= 0x0F;
    TL1   = 0xE6;
    TH1   = 0xFF;
    ET1   = 0;
    TR1   = 1;
    TI    = 1;			/* 允许 printf 发送第一个字节 */
}

/* printf 重定向到串口 */
char putchar(char c)
{
    SBUF = c;
    while (!TI);
    TI = 0;
    return c;
}

/* -------- DS18B20 -------- */
float DS18B20_Read()
{
    unsigned char low, high;
    unsigned int  raw;

    EA = 0;
    init_ds18b20();
    Write_DS18B20(0xCC);
    Write_DS18B20(0x44);
    EA = 1;

    Delay_OneWire(62500);       /* 等待转换完成，12MHz 12T 下约 750ms */

    EA = 0;
    init_ds18b20();
    Write_DS18B20(0xCC);
    Write_DS18B20(0xBE);
    low  = Read_DS18B20();
    high = Read_DS18B20();
    EA = 1;

    raw = ((unsigned int)high << 8) | low;
    return (float)raw / 16.0;
}

/* -------- PCF8591 -------- */
unsigned char PCF8591_Read(unsigned char channel)
{
    unsigned char val;

    EA = 0;

    I2CStart();
    I2CSendByte(0x90);
    I2CWaitAck();
    I2CSendByte(channel & 0x03);   /* 直接传通道号，不加 0x40 */
    I2CWaitAck();

    I2CStart();                    /* Restart，不 Stop */
    I2CSendByte(0x91);
    I2CWaitAck();
    val = I2CReceiveByte();
    I2CSendAck(1);
    I2CStop();

    EA = 1;

    return val;
}

void Nixie_Show()
{
	static unsigned char pos = 0;
	Y7C(0xff);
	Y6C(0x01 << pos);
	Y7C(Nixie_Value[pos]);
	if(++pos == 8) pos = 0;
}

unsigned char Key_Scan()
{
	unsigned char key_temp , key_value = 0;
	
	P3 |= 0x0f;
	key_temp = P3 & 0x0f;
	
	switch(~key_temp)
	{
		case 0xf8: key_value = 4; break;
		case 0xf4: key_value = 5; break;
		case 0xf2: key_value = 6; break;
		case 0xf1: key_value = 7; break;
		default: key_value = 0; break;
	}
	return key_value;
}

void Timer0_Init(void)		//1����@12.000MHz
{
	AUXR &= 0x7F;			//��ʱ��ʱ��12Tģʽ
	TMOD &= 0xF0;			//���ö�ʱ��ģʽ
	TL0 = 0x18;				//���ö�ʱ��ʼֵ
	TH0 = 0xFC;				//���ö�ʱ��ʼֵ
	TF0 = 0;				//���TF0��־
	TR0 = 1;				//��ʱ��0��ʼ��ʱ
	ET0 = 1;				//ʹ�ܶ�ʱ��0�ж�
}

void System_Init()
{
	Y4C(0xff);
	Y5C(0x00);
	Y6C(0xff);
	Y7C(0xff);
	Timer0_Init();
	EA = 1;
}

void Key_Proc()
{
	static unsigned char key_old = 0;
	unsigned char key_down, key_temp;
	if(cnt_key < 10) return;
	cnt_key = 0;

	key_temp = Key_Scan();
	key_down = key_temp & (key_temp ^ key_old);
	key_old  = key_temp;

	switch(key_down)
	{
	}
}

void Nixie_Proc()
{

}

void Led_Proc()
{
	
}

void main()
{
	float temp;
	unsigned char light;

	System_Init();
	UART_Init();

	while(1)
	{
		Key_Proc();
		Nixie_Proc();
		Led_Proc();

		/* 每 30000 次 1ms 中断 = 30 秒采集一次（与前端刷新节奏对齐） */
		if(cnt_sample >= 30000)
		{
			cnt_sample = 0;
			temp  = DS18B20_Read();
			Ad_Read(0);                     /* 丢弃第一次（上次转换结果） */
			/* 本板光敏电阻接分压下臂：原始 ADC 越暗越大、越亮越小。
			   取反成"亮度"语义（越亮越大），与后端/前端"高=亮"约定一致。 */
			light = 255 - Ad_Read(0);
			printf("T:%.1f,L:%bu\r\n", temp, light);
		}
	}
}


void Timer0_Isr(void) interrupt 1
{
	Nixie_Show();
	if(cnt_key)  cnt_key--;
	cnt_sample++;
}
