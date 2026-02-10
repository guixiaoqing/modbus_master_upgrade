# 在原有代码基础上添加以下函数

def send_upgrade_file(file_path, slave_address, start_address=0x500F):
    """
    发送升级文件的主函数
    """
    if not os.path.exists(file_path):
        print(f"升级文件不存在: {file_path}")
        return False
    
    print(f"\n开始升级: {file_path}")
    print("=" * 50)
    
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
    chunk_size = 50
    current_address = start_address
    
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
            return False
        
        current_address += len(chunk)
        time.sleep(0.01)
    
    print(f"\n\n✓ 升级文件发送完成")
    print(f"最后地址: 0x{current_address-1:04X}")
    
    return True

# 在主程序中添加升级选项
if __name__ == "__main__":
    slave_address = 1
    start_address = 0x5015
    
    # 检查命令行参数
  
    file_path = 'firmware.bin'
    if send_upgrade_file(file_path, slave_address, start_address):
        print("升级成功!")
    else:
        print("升级失败!")
       