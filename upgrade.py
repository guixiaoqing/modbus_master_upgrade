import time
import os
from pymodbus.client import ModbusSerialClient  # 修正：直接从 pymodbus.client 导入
import os
import struct
import hashlib
# 配置 Modbus 客户端
client = ModbusSerialClient(
    port='COM3',  # 串口
    baudrate=115200,  # 波特率
    stopbits=1,
    parity='N',
    bytesize=8,
    timeout=2,
    retries=4,             # 重试次数（关键参数！）
)

# 连接主站
if not client.connect():
    print("无法连接到 Modbus 主站")
    exit(1)

# 写多个寄存器 (功能码 0x10)
def write_multiple_registers(start_address, values, slave_address):
    """
    使用 Modbus 功能码 0x10 写多个寄存器
    :param start_address: 寄存器起始地址
    :param values: 要写入的寄存器值（列表）
    :param slave_address: 从机地址
    """
    # 使用 device_id 作为从机地址
    result = client.write_registers(start_address, values, device_id=slave_address)  # 使用 device_id
    
    if result.isError():
        print(f"写入寄存器失败: {result}")
   # else:
        #print(f"成功写入寄存器 {len(values)} 个寄存器")
    return result
def read_multiple_registers(start_address, count, slave_address):
    
    result = client.read_holding_registers(  address=start_address,count=count,device_id=slave_address)  # 使用 device_id
    
    if result.isError():
        print(f"读取寄存器失败: {result}")
   # else:
        #print(f"成功写入寄存器 {len(values)} 个寄存器")
    return result.registers 

def send_file_info(self, file_info, start_address, slave_address):
    """发送文件信息"""
    result = self.client.write_registers(
        address=start_address,
        values=file_info,
        device_id=slave_address
    )
    
    if result.isError():
        print(f"发送文件信息失败: {result}")
        return False
    
    print(f"✓ 文件信息已发送到地址 0x{start_address:04X}")
    return True
def add_filename_fixed(file_info, filename, max_length=20):
    """
    添加固定长度的文件名到file_info
    max_length: 文件名最大长度（以字符计，UTF-8编码）
    """
    # 1. 确保文件名是字节序列
    if isinstance(filename, str):
        filename_bytes = filename.encode('utf-8')
    else:
        filename_bytes = filename
    
    # 2. 截断或填充到固定长度
    if len(filename_bytes) > max_length:
        filename_bytes = filename_bytes[:max_length]
    else:
        # 用0填充
        filename_bytes = filename_bytes.ljust(max_length, b'\x00')
    
    # 3. 将字节转换为16位整数添加到file_info
    for i in range(0, max_length, 2):
        if i + 1 < len(filename_bytes):
            # 两个字节组合成一个16位整数
            value = (filename_bytes[i] ) | (filename_bytes[i + 1]<< 8)
        elif i < len(filename_bytes):
            # 只剩一个字节，高位补0
            value = filename_bytes[i] << 8
        else:
            value = 0
        file_info.append(value)
    
    return file_info
def send_upgrade_file(file_path, slave_address, start_address=0x500F):
    """
    发送升级文件的主函数
    """
    if not os.path.exists(file_path):
        print(f"升级文件不存在: {file_path}")
        return False
    
    print(f"\n开始升级: {file_path}")
    print("=" * 50)
    file_name = os.path.basename(file_path)
    # 读取文件
    with open(file_path, 'rb') as f:
        data = f.read()
    
    file_size = len(data)
    print(f"文件大小: {file_size} 字节")
    
    # 填充为偶数
    if file_size % 2 != 0:
        data += b'\xFF'
        file_size += 1
    
    # 转换为寄存器
    registers = []
    for i in range(0, file_size, 2):
        value = struct.unpack('>H', data[i:i+2])[0]
        registers.append(value)
    
    total_registers = len(registers)
    print(f"寄存器总数: {total_registers}")
    
    # 分块发送（每块50个寄存器）
    chunk_size = 40
    current_address = 0x5006
    file_info = []
    # 1. 文件大小（2个寄存器）
   # file_info.append(((total_registers*2) >> 16)  & 0xFFFF)          # 低16位
   # file_info.append((total_registers*2)  & 0xFFFF)          # 低16位
   # file_info.append(0x3032)#ccrc
    
  #  name_len = len(file_name)
  #  file_info.append(name_len)#ccrc
        # 转换为ASCII码
    # for char in file_name:
    #     file_info.append(ord(char))
    file_info.append(chunk_size) 
    #add_filename_fixed(file_info,file_name)
    # 发送文件信息
    if not write_multiple_registers(4, file_info, slave_address):
        print(f"错误：文件信息发送失败")
        return False
    
    #current_address += len(chunk)
    current_address = 40
    time.sleep(0.01)
    for i in range(0, total_registers, chunk_size):
        end_idx = min(i + chunk_size, total_registers)
        chunk = registers[i:end_idx]
        chunk_num = i // chunk_size + 1
        total_chunks = (total_registers + chunk_size - 1) // chunk_size
        
        progress = (end_idx / total_registers) * 100
        print(f"\r发送进度: {progress:6.2f}% [{chunk_num}/{total_chunks}]", end="")
        
        # 发送当前块
        if not write_multiple_registers(current_address, chunk, slave_address):
            print(f"\n块 {chunk_num} 发送失败")
            #return False
        result=1
        # while result==1 :
        #     reg = read_multiple_registers(3,1,1)
        #     result = reg[0]
        #     print(f"\n状态{result}")
        #     #current_address += len(chunk)
        #     time.sleep(0.1)
    
    print(f"\n\n✓ 升级文件发送完成")
    print(f"最后地址: 0x{current_address-1:04X}")
    
    return True
# 主程序入口
if __name__ == "__main__":
    slave_address = 1  # 从机地址
    start_address = 0X5000  # 寄存器起始地址（从地址 0x500F 开始）
    # 要写入的寄存器数据
    file_path = 'firmware.bin'
    start_time = time.time()
    if send_upgrade_file(file_path, slave_address, start_address):
        print("升级成功!")
    else:
        print("升级失败!")
    end_time = time.time()
    elapsed_time = end_time - start_time
    print(f"程序运行时间: {elapsed_time:.6f} 秒")
    # 输出要写入的数据
   # print(f"将要写入寄存器数据: {values_to_write}")
    
    # 写入寄存器
    #write_multiple_registers(start_address, values_to_write, slave_address)

    # 关闭连接
    client.close()
    print("操作完成")
