import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np


class SAES:
    def __init__(self):
        # S盒和逆S盒
        self.S_BOX = [
            [0x9, 0x4, 0xA, 0xB],
            [0xD, 0x1, 0x8, 0x5],
            [0x6, 0x2, 0x0, 0x3],
            [0xC, 0xE, 0xF, 0x7]
        ]

        self.INV_S_BOX = [
            [0xA, 0x5, 0x9, 0xB],
            [0x1, 0x7, 0x8, 0xF],
            [0x6, 0x0, 0x2, 0x3],
            [0xC, 0x4, 0xD, 0xE]
        ]

        # 列混淆矩阵
        self.MIX_MATRIX = [[1, 4], [4, 1]]
        self.INV_MIX_MATRIX = [[9, 2], [2, 9]]

        # RCON常数
        self.RCON = [0x80, 0x30]

    def hex_to_bin(self, hex_str, length=16):
        """十六进制转二进制"""
        return bin(int(hex_str, 16))[2:].zfill(length)

    def bin_to_hex(self, bin_str):
        """二进制转十六进制"""
        return hex(int(bin_str, 2))[2:].upper().zfill(4)

    def string_to_bin(self, text):
        """字符串转二进制"""
        result = ""
        for char in text:
            result += bin(ord(char))[2:].zfill(8)
        return result

    def bin_to_string(self, bin_str):
        """二进制转字符串"""
        result = ""
        for i in range(0, len(bin_str), 8):
            result += chr(int(bin_str[i:i + 8], 2))
        return result

    def nibble_substitution(self, state, inverse=False):
        """半字节代替"""
        s_box = self.INV_S_BOX if inverse else self.S_BOX
        new_state = [[0, 0], [0, 0]]

        for i in range(2):
            for j in range(2):
                nibble = state[i][j]
                row = (nibble >> 2) & 0x3
                col = nibble & 0x3
                new_state[i][j] = s_box[row][col]

        return new_state

    def shift_rows(self, state, inverse=False):
        """行移位"""
        new_state = [state[0][:], state[1][:]]
        if not inverse:
            new_state[1] = [state[1][1], state[1][0]]
        else:
            new_state[1] = [state[1][1], state[1][0]]
        return new_state

    def gf_mult(self, a, b):
        """GF(2^4)乘法"""
        if a == 0 or b == 0:
            return 0

        # 乘法表（基于x^4 + x + 1）
        mult_table = [
            [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            [0, 2, 4, 6, 8, 10, 12, 14, 3, 1, 7, 5, 11, 9, 15, 13],
            [0, 3, 6, 5, 12, 15, 10, 9, 11, 8, 13, 14, 7, 4, 1, 2],
            [0, 4, 8, 12, 3, 7, 11, 15, 6, 2, 14, 10, 5, 1, 13, 9],
            [0, 5, 10, 15, 7, 2, 13, 8, 14, 11, 4, 1, 9, 12, 3, 6],
            [0, 6, 12, 10, 11, 13, 7, 1, 5, 3, 9, 15, 14, 8, 2, 4],
            [0, 7, 14, 9, 15, 8, 1, 6, 13, 10, 3, 4, 2, 5, 12, 11],
            [0, 8, 3, 11, 6, 14, 5, 13, 12, 4, 15, 7, 10, 2, 9, 1],
            [0, 9, 1, 8, 2, 11, 3, 10, 4, 13, 5, 12, 6, 15, 7, 14],
            [0, 10, 7, 13, 14, 4, 9, 3, 15, 5, 8, 2, 1, 11, 6, 12],
            [0, 11, 5, 14, 10, 1, 15, 4, 7, 12, 2, 9, 13, 6, 8, 3],
            [0, 12, 11, 7, 5, 9, 14, 2, 10, 6, 1, 13, 15, 3, 4, 8],
            [0, 13, 9, 4, 1, 12, 8, 5, 2, 15, 11, 6, 3, 14, 10, 7],
            [0, 14, 15, 1, 13, 3, 2, 12, 9, 7, 6, 8, 4, 10, 11, 5],
            [0, 15, 13, 2, 9, 6, 4, 11, 1, 14, 12, 3, 8, 7, 5, 10]
        ]

        return mult_table[a][b]

    def mix_columns(self, state, inverse=False):
        """列混淆"""
        matrix = self.INV_MIX_MATRIX if inverse else self.MIX_MATRIX
        new_state = [[0, 0], [0, 0]]

        for i in range(2):
            for j in range(2):
                result = 0
                for k in range(2):
                    result ^= self.gf_mult(matrix[i][k], state[k][j])
                new_state[i][j] = result

        return new_state

    def add_round_key(self, state, round_key):
        """轮密钥加"""
        new_state = [[0, 0], [0, 0]]
        for i in range(2):
            for j in range(2):
                new_state[i][j] = state[i][j] ^ round_key[i][j]
        return new_state

    def key_expansion(self, key):
        """密钥扩展"""
        # 将16位密钥转换为两个字节
        w0 = (key >> 8) & 0xFF
        w1 = key & 0xFF

        # 第一轮密钥
        w2 = w0 ^ self.g_function(w1, 1)
        w3 = w2 ^ w1

        # 第二轮密钥
        w4 = w2 ^ self.g_function(w3, 2)
        w5 = w4 ^ w3

        # 构建轮密钥
        keys = []
        keys.append(self.words_to_state(w0, w1))  # K0
        keys.append(self.words_to_state(w2, w3))  # K1
        keys.append(self.words_to_state(w4, w5))  # K2

        return keys

    def g_function(self, word, round_num):
        """g函数用于密钥扩展"""
        # 循环左移4位
        rotated = ((word << 4) | (word >> 4)) & 0xFF

        # 半字节代替
        nibble1 = (rotated >> 4) & 0xF
        nibble2 = rotated & 0xF

        row1, col1 = (nibble1 >> 2) & 0x3, nibble1 & 0x3
        row2, col2 = (nibble2 >> 2) & 0x3, nibble2 & 0x3

        sub_nibble1 = self.S_BOX[row1][col1]
        sub_nibble2 = self.S_BOX[row2][col2]

        substituted = (sub_nibble1 << 4) | sub_nibble2

        # 与轮常数异或
        return substituted ^ self.RCON[round_num - 1]

    def words_to_state(self, word1, word2):
        """将两个字转换为状态矩阵"""
        state = [[0, 0], [0, 0]]
        state[0][0] = (word1 >> 4) & 0xF
        state[1][0] = word1 & 0xF
        state[0][1] = (word2 >> 4) & 0xF
        state[1][1] = word2 & 0xF
        return state

    def state_to_words(self, state):
        """将状态矩阵转换为两个字"""
        word1 = (state[0][0] << 4) | state[1][0]
        word2 = (state[0][1] << 4) | state[1][1]
        return word1, word2

    def encrypt(self, plaintext, key):
        """加密函数"""
        # 扩展密钥
        round_keys = self.key_expansion(key)

        # 初始状态
        state = self.words_to_state((plaintext >> 8) & 0xFF, plaintext & 0xFF)

        # 第0轮：轮密钥加
        state = self.add_round_key(state, round_keys[0])

        # 第1轮：完整轮
        state = self.nibble_substitution(state)
        state = self.shift_rows(state)
        state = self.mix_columns(state)
        state = self.add_round_key(state, round_keys[1])

        # 第2轮：简化轮
        state = self.nibble_substitution(state)
        state = self.shift_rows(state)
        state = self.add_round_key(state, round_keys[2])

        # 返回密文
        word1, word2 = self.state_to_words(state)
        return (word1 << 8) | word2

    def decrypt(self, ciphertext, key):
        """解密函数"""
        # 扩展密钥
        round_keys = self.key_expansion(key)

        # 初始状态
        state = self.words_to_state((ciphertext >> 8) & 0xFF, ciphertext & 0xFF)

        # 第0轮：轮密钥加（K2）
        state = self.add_round_key(state, round_keys[2])

        # 第1轮：逆行移位、逆半字节代替、轮密钥加（K1）、逆列混淆
        state = self.shift_rows(state, inverse=True)
        state = self.nibble_substitution(state, inverse=True)
        state = self.add_round_key(state, round_keys[1])
        state = self.mix_columns(state, inverse=True)

        # 第2轮：逆行移位、逆半字节代替、轮密钥加（K0）
        state = self.shift_rows(state, inverse=True)
        state = self.nibble_substitution(state, inverse=True)
        state = self.add_round_key(state, round_keys[0])

        # 返回明文
        word1, word2 = self.state_to_words(state)
        return (word1 << 8) | word2

    def double_encrypt(self, plaintext, key1, key2):
        """双重加密"""
        intermediate = self.encrypt(plaintext, key1)
        return self.encrypt(intermediate, key2)

    def double_decrypt(self, ciphertext, key1, key2):
        """双重解密"""
        intermediate = self.decrypt(ciphertext, key2)
        return self.decrypt(intermediate, key1)

    def triple_encrypt(self, plaintext, key1, key2, key3=None):
        """三重加密"""
        if key3 is None:
            # 使用32位密钥模式
            intermediate1 = self.encrypt(plaintext, key1)
            intermediate2 = self.decrypt(intermediate1, key2)
            return self.encrypt(intermediate2, key1)
        else:
            # 使用48位密钥模式
            intermediate1 = self.encrypt(plaintext, key1)
            intermediate2 = self.encrypt(intermediate1, key2)
            return self.encrypt(intermediate2, key3)

    def triple_decrypt(self, ciphertext, key1, key2, key3=None):
        """三重解密"""
        if key3 is None:
            # 使用32位密钥模式
            intermediate1 = self.decrypt(ciphertext, key1)
            intermediate2 = self.encrypt(intermediate1, key2)
            return self.decrypt(intermediate2, key1)
        else:
            # 使用48位密钥模式
            intermediate1 = self.decrypt(ciphertext, key3)
            intermediate2 = self.decrypt(intermediate1, key2)
            return self.decrypt(intermediate2, key1)

    def cbc_encrypt(self, plaintext_blocks, key, iv):
        """CBC模式加密"""
        ciphertext_blocks = []
        previous_block = iv

        for block in plaintext_blocks:
            # 与前一密文块异或
            xored_block = block ^ previous_block
            # 加密
            encrypted_block = self.encrypt(xored_block, key)
            ciphertext_blocks.append(encrypted_block)
            previous_block = encrypted_block

        return ciphertext_blocks

    def cbc_decrypt(self, ciphertext_blocks, key, iv):
        """CBC模式解密"""
        plaintext_blocks = []
        previous_block = iv

        for block in ciphertext_blocks:
            # 解密
            decrypted_block = self.decrypt(block, key)
            # 与前一密文块异或
            xored_block = decrypted_block ^ previous_block
            plaintext_blocks.append(xored_block)
            previous_block = block

        return plaintext_blocks


class SAESGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("S-AES加解密系统")
        self.root.geometry("800x600")

        self.saes = SAES()

        # 创建选项卡
        self.tab_control = ttk.Notebook(root)

        # 第1关：基本测试
        self.tab1 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab1, text='第1关：基本测试')

        # 第2关：交叉测试
        self.tab2 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab2, text='第2关：交叉测试')

        # 第3关：扩展功能
        self.tab3 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab3, text='第3关：扩展功能')

        # 第4关：多重加密
        self.tab4 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab4, text='第4关：多重加密')

        # 第5关：工作模式
        self.tab5 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab5, text='第5关：工作模式')

        self.tab_control.pack(expand=1, fill='both')

        # 初始化各个选项卡
        self.init_tab1()
        self.init_tab2()
        self.init_tab3()
        self.init_tab4()
        self.init_tab5()

    def init_tab1(self):
        """初始化第1关：基本测试"""
        # 输入框架
        input_frame = ttk.LabelFrame(self.tab1, text="输入", padding=10)
        input_frame.pack(fill='x', padx=10, pady=5)

        ttk.Label(input_frame, text="明文 (16位十六进制):").grid(row=0, column=0, sticky='w')
        self.plaintext_entry = ttk.Entry(input_frame, width=20)
        self.plaintext_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="密钥 (16位十六进制):").grid(row=1, column=0, sticky='w')
        self.key_entry = ttk.Entry(input_frame, width=20)
        self.key_entry.grid(row=1, column=1, padx=5, pady=5)

        # 按钮框架
        button_frame = ttk.Frame(self.tab1)
        button_frame.pack(fill='x', padx=10, pady=5)

        ttk.Button(button_frame, text="加密", command=self.encrypt_basic).pack(side='left', padx=5)
        ttk.Button(button_frame, text="解密", command=self.decrypt_basic).pack(side='left', padx=5)
        ttk.Button(button_frame, text="清空", command=self.clear_tab1).pack(side='left', padx=5)

        # 输出框架
        output_frame = ttk.LabelFrame(self.tab1, text="输出", padding=10)
        output_frame.pack(fill='both', expand=True, padx=10, pady=5)

        self.result_text = tk.Text(output_frame, height=10, width=80)
        self.result_text.pack(fill='both', expand=True)

    def init_tab2(self):
        """初始化第2关：交叉测试"""
        info_frame = ttk.LabelFrame(self.tab2, text="交叉测试说明", padding=10)
        info_frame.pack(fill='x', padx=10, pady=5)

        info_text = """交叉测试验证不同系统上的S-AES实现是否兼容。

使用方法：
1. 生成测试用例并分享给其他组
2. 使用其他组的测试用例验证自己的程序
3. 双方程序应能得到相同的结果"""

        info_label = ttk.Label(info_frame, text=info_text, justify='left')
        info_label.pack(anchor='w')

        # 生成测试用例框架
        generate_frame = ttk.LabelFrame(self.tab2, text="生成测试用例", padding=10)
        generate_frame.pack(fill='x', padx=10, pady=5)

        ttk.Button(generate_frame, text="生成测试用例", command=self.generate_test_case).pack(pady=5)

        # 验证其他组用例框架
        verify_frame = ttk.LabelFrame(self.tab2, text="验证其他组测试用例", padding=10)
        verify_frame.pack(fill='x', padx=10, pady=5)

        ttk.Label(verify_frame, text="明文:").grid(row=0, column=0, sticky='w')
        self.cross_plain = ttk.Entry(verify_frame, width=20)
        self.cross_plain.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(verify_frame, text="密钥:").grid(row=1, column=0, sticky='w')
        self.cross_key = ttk.Entry(verify_frame, width=20)
        self.cross_key.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(verify_frame, text="密文:").grid(row=2, column=0, sticky='w')
        self.cross_cipher = ttk.Entry(verify_frame, width=20)
        self.cross_cipher.grid(row=2, column=1, padx=5, pady=2)

        verify_button_frame = ttk.Frame(verify_frame)
        verify_button_frame.grid(row=3, column=0, columnspan=2, pady=10)

        ttk.Button(verify_button_frame, text="加密验证", command=self.verify_encryption).pack(side='left', padx=5)
        ttk.Button(verify_button_frame, text="解密验证", command=self.verify_decryption).pack(side='left', padx=5)
        ttk.Button(verify_button_frame, text="清空", command=self.clear_tab2).pack(side='left', padx=5)

        # 结果显示
        self.cross_test_text = tk.Text(self.tab2, height=15, width=80)
        self.cross_test_text.pack(fill='both', expand=True, padx=10, pady=5)

    def init_tab3(self):
        """初始化第3关：扩展功能"""
        # ASCII加密框架
        ascii_frame = ttk.LabelFrame(self.tab3, text="ASCII字符串加解密", padding=10)
        ascii_frame.pack(fill='x', padx=10, pady=5)

        ttk.Label(ascii_frame, text="ASCII字符串:").grid(row=0, column=0, sticky='w')
        self.ascii_input = ttk.Entry(ascii_frame, width=30)
        self.ascii_input.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(ascii_frame, text="密钥 (16位十六进制):").grid(row=1, column=0, sticky='w')
        self.ascii_key = ttk.Entry(ascii_frame, width=20)
        self.ascii_key.grid(row=1, column=1, padx=5, pady=5)

        button_frame = ttk.Frame(ascii_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=10)

        ttk.Button(button_frame, text="加密字符串", command=self.encrypt_ascii).pack(side='left', padx=5)
        ttk.Button(button_frame, text="解密字符串", command=self.decrypt_ascii).pack(side='left', padx=5)
        ttk.Button(button_frame, text="清空", command=self.clear_tab3).pack(side='left', padx=5)

        self.ascii_result = tk.Text(ascii_frame, height=8, width=80)
        self.ascii_result.grid(row=3, column=0, columnspan=2, pady=5)

    def init_tab4(self):
        """初始化第4关：多重加密"""
        # 双重加密框架
        double_frame = ttk.LabelFrame(self.tab4, text="双重加密", padding=10)
        double_frame.pack(fill='x', padx=10, pady=5)

        ttk.Label(double_frame, text="明文 (16位十六进制):").grid(row=0, column=0, sticky='w')
        self.double_plain = ttk.Entry(double_frame, width=20)
        self.double_plain.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(double_frame, text="密钥1 (16位):").grid(row=1, column=0, sticky='w')
        self.key1_entry = ttk.Entry(double_frame, width=20)
        self.key1_entry.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(double_frame, text="密钥2 (16位):").grid(row=2, column=0, sticky='w')
        self.key2_entry = ttk.Entry(double_frame, width=20)
        self.key2_entry.grid(row=2, column=1, padx=5, pady=2)

        double_button_frame = ttk.Frame(double_frame)
        double_button_frame.grid(row=3, column=0, columnspan=2, pady=5)

        ttk.Button(double_button_frame, text="双重加密", command=self.double_encrypt).pack(side='left', padx=5)
        ttk.Button(double_button_frame, text="双重解密", command=self.double_decrypt).pack(side='left', padx=5)
        ttk.Button(double_button_frame, text="清空", command=self.clear_double).pack(side='left', padx=5)

        self.double_result = tk.Text(double_frame, height=5, width=80)
        self.double_result.grid(row=4, column=0, columnspan=2, pady=5)

        # 三重加密框架
        triple_frame = ttk.LabelFrame(self.tab4, text="三重加密", padding=10)
        triple_frame.pack(fill='x', padx=10, pady=5)

        ttk.Label(triple_frame, text="明文 (16位十六进制):").grid(row=0, column=0, sticky='w')
        self.triple_plain = ttk.Entry(triple_frame, width=20)
        self.triple_plain.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(triple_frame, text="密钥1 (16位):").grid(row=1, column=0, sticky='w')
        self.triple_key1 = ttk.Entry(triple_frame, width=20)
        self.triple_key1.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(triple_frame, text="密钥2 (16位):").grid(row=2, column=0, sticky='w')
        self.triple_key2 = ttk.Entry(triple_frame, width=20)
        self.triple_key2.grid(row=2, column=1, padx=5, pady=2)

        ttk.Label(triple_frame, text="密钥3 (16位，可选):").grid(row=3, column=0, sticky='w')
        self.triple_key3 = ttk.Entry(triple_frame, width=20)
        self.triple_key3.grid(row=3, column=1, padx=5, pady=2)

        triple_button_frame = ttk.Frame(triple_frame)
        triple_button_frame.grid(row=4, column=0, columnspan=2, pady=5)

        ttk.Button(triple_button_frame, text="三重加密", command=self.triple_encrypt).pack(side='left', padx=5)
        ttk.Button(triple_button_frame, text="三重解密", command=self.triple_decrypt).pack(side='left', padx=5)
        ttk.Button(triple_button_frame, text="清空", command=self.clear_triple).pack(side='left', padx=5)

        self.triple_result = tk.Text(triple_frame, height=5, width=80)
        self.triple_result.grid(row=5, column=0, columnspan=2, pady=5)

    def init_tab5(self):
        """初始化第5关：工作模式"""
        cbc_frame = ttk.LabelFrame(self.tab5, text="CBC模式", padding=10)
        cbc_frame.pack(fill='both', expand=True, padx=10, pady=5)

        ttk.Label(cbc_frame, text="明文 (多个16位十六进制，用空格分隔):").grid(row=0, column=0, sticky='w')
        self.cbc_plain = ttk.Entry(cbc_frame, width=50)
        self.cbc_plain.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(cbc_frame, text="密钥 (16位十六进制):").grid(row=1, column=0, sticky='w')
        self.cbc_key = ttk.Entry(cbc_frame, width=20)
        self.cbc_key.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(cbc_frame, text="初始向量IV (16位十六进制):").grid(row=2, column=0, sticky='w')
        self.cbc_iv = ttk.Entry(cbc_frame, width=20)
        self.cbc_iv.grid(row=2, column=1, padx=5, pady=2)

        cbc_button_frame = ttk.Frame(cbc_frame)
        cbc_button_frame.grid(row=3, column=0, columnspan=2, pady=10)

        ttk.Button(cbc_button_frame, text="CBC加密", command=self.cbc_encrypt).pack(side='left', padx=5)
        ttk.Button(cbc_button_frame, text="CBC解密", command=self.cbc_decrypt).pack(side='left', padx=5)
        ttk.Button(cbc_button_frame, text="篡改测试", command=self.cbc_tamper_test).pack(side='left', padx=5)
        ttk.Button(cbc_button_frame, text="清空", command=self.clear_tab5).pack(side='left', padx=5)

        self.cbc_result = tk.Text(cbc_frame, height=10, width=80)
        self.cbc_result.grid(row=4, column=0, columnspan=2, pady=5)

    def encrypt_basic(self):
        """基本加密"""
        try:
            plaintext = int(self.plaintext_entry.get(), 16)
            key = int(self.key_entry.get(), 16)

            ciphertext = self.saes.encrypt(plaintext, key)

            self.result_text.delete(1.0, tk.END)
            self.result_text.insert(tk.END, f"明文: {hex(plaintext)}\n")
            self.result_text.insert(tk.END, f"密钥: {hex(key)}\n")
            self.result_text.insert(tk.END, f"密文: {hex(ciphertext)}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def decrypt_basic(self):
        """基本解密"""
        try:
            ciphertext = int(self.plaintext_entry.get(), 16)
            key = int(self.key_entry.get(), 16)

            plaintext = self.saes.decrypt(ciphertext, key)

            self.result_text.delete(1.0, tk.END)
            self.result_text.insert(tk.END, f"密文: {hex(ciphertext)}\n")
            self.result_text.insert(tk.END, f"密钥: {hex(key)}\n")
            self.result_text.insert(tk.END, f"明文: {hex(plaintext)}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def clear_tab1(self):
        """清空第1关内容"""
        self.plaintext_entry.delete(0, tk.END)
        self.key_entry.delete(0, tk.END)
        self.result_text.delete(1.0, tk.END)

    def generate_test_case(self):
        """生成交叉测试用例"""
        import random

        test_cases = []
        for i in range(3):
            plaintext = random.randint(0, 0xFFFF)
            key = random.randint(0, 0xFFFF)
            ciphertext = self.saes.encrypt(plaintext, key)

            test_cases.append({
                'plaintext': plaintext,
                'key': key,
                'ciphertext': ciphertext
            })

        self.cross_test_text.delete(1.0, tk.END)
        self.cross_test_text.insert(tk.END, "交叉测试用例:\n\n")

        for i, case in enumerate(test_cases, 1):
            self.cross_test_text.insert(tk.END, f"测试用例 {i}:\n")
            self.cross_test_text.insert(tk.END, f"  明文: {hex(case['plaintext'])}\n")
            self.cross_test_text.insert(tk.END, f"  密钥: {hex(case['key'])}\n")
            self.cross_test_text.insert(tk.END, f"  密文: {hex(case['ciphertext'])}\n\n")

    def verify_encryption(self):
        """验证加密兼容性"""
        try:
            plaintext = int(self.cross_plain.get(), 16)
            key = int(self.cross_key.get(), 16)
            expected_cipher = int(self.cross_cipher.get(), 16)

            # 使用自己的程序加密
            actual_cipher = self.saes.encrypt(plaintext, key)

            self.cross_test_text.delete(1.0, tk.END)
            self.cross_test_text.insert(tk.END, "=== 加密验证结果 ===\n\n")
            self.cross_test_text.insert(tk.END, f"明文: {hex(plaintext)}\n")
            self.cross_test_text.insert(tk.END, f"密钥: {hex(key)}\n")
            self.cross_test_text.insert(tk.END, f"预期密文: {hex(expected_cipher)}\n")
            self.cross_test_text.insert(tk.END, f"实际密文: {hex(actual_cipher)}\n")
            self.cross_test_text.insert(tk.END,
                                        f"验证结果: {'✓ 成功' if expected_cipher == actual_cipher else '✗ 失败'}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def verify_decryption(self):
        """验证解密兼容性"""
        try:
            ciphertext = int(self.cross_cipher.get(), 16)
            key = int(self.cross_key.get(), 16)
            expected_plain = int(self.cross_plain.get(), 16)

            # 使用自己的程序解密
            actual_plain = self.saes.decrypt(ciphertext, key)

            self.cross_test_text.delete(1.0, tk.END)
            self.cross_test_text.insert(tk.END, "=== 解密验证结果 ===\n\n")
            self.cross_test_text.insert(tk.END, f"密文: {hex(ciphertext)}\n")
            self.cross_test_text.insert(tk.END, f"密钥: {hex(key)}\n")
            self.cross_test_text.insert(tk.END, f"预期明文: {hex(expected_plain)}\n")
            self.cross_test_text.insert(tk.END, f"实际明文: {hex(actual_plain)}\n")
            self.cross_test_text.insert(tk.END,
                                        f"验证结果: {'✓ 成功' if expected_plain == actual_plain else '✗ 失败'}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def clear_tab2(self):
        """清空第2关内容"""
        self.cross_plain.delete(0, tk.END)
        self.cross_key.delete(0, tk.END)
        self.cross_cipher.delete(0, tk.END)
        self.cross_test_text.delete(1.0, tk.END)

    def encrypt_ascii(self):
        """ASCII字符串加密"""
        try:
            text = self.ascii_input.get()
            key = int(self.ascii_key.get(), 16)

            if not text:
                messagebox.showwarning("输入错误", "请输入要加密的字符串")
                return

            # 确保文本长度为偶数
            if len(text) % 2 != 0:
                text += ' '

            encrypted_blocks = []
            for i in range(0, len(text), 2):
                block = (ord(text[i]) << 8) | ord(text[i + 1])
                encrypted_block = self.saes.encrypt(block, key)
                encrypted_blocks.append(encrypted_block)

            self.ascii_result.delete(1.0, tk.END)
            self.ascii_result.insert(tk.END, f"原始文本: {text}\n")
            self.ascii_result.insert(tk.END, f"文本长度: {len(text)} 字符\n")
            self.ascii_result.insert(tk.END, f"密钥: {hex(key)}\n")
            self.ascii_result.insert(tk.END, f"加密结果 (十六进制): ")
            for block in encrypted_blocks:
                self.ascii_result.insert(tk.END, f"{hex(block)} ")
            self.ascii_result.insert(tk.END, f"\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的密钥")

    def decrypt_ascii(self):
        """ASCII字符串解密"""
        try:
            # 解析十六进制块
            hex_blocks = self.ascii_input.get().split()
            key = int(self.ascii_key.get(), 16)

            if not hex_blocks:
                messagebox.showwarning("输入错误", "请输入要解密的十六进制块")
                return

            decrypted_text = ""
            for hex_block in hex_blocks:
                block = int(hex_block, 16)
                decrypted_block = self.saes.decrypt(block, key)
                char1 = chr((decrypted_block >> 8) & 0xFF)
                char2 = chr(decrypted_block & 0xFF)
                decrypted_text += char1 + char2

            self.ascii_result.delete(1.0, tk.END)
            self.ascii_result.insert(tk.END, f"密文块: {' '.join(hex_blocks)}\n")
            self.ascii_result.insert(tk.END, f"密钥: {hex(key)}\n")
            self.ascii_result.insert(tk.END, f"解密文本: {decrypted_text}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的十六进制密文和密钥")

    def clear_tab3(self):
        """清空第3关内容"""
        self.ascii_input.delete(0, tk.END)
        self.ascii_key.delete(0, tk.END)
        self.ascii_result.delete(1.0, tk.END)

    def double_encrypt(self):
        """双重加密"""
        try:
            plaintext = int(self.double_plain.get(), 16)
            key1 = int(self.key1_entry.get(), 16)
            key2 = int(self.key2_entry.get(), 16)

            ciphertext = self.saes.double_encrypt(plaintext, key1, key2)

            self.double_result.delete(1.0, tk.END)
            self.double_result.insert(tk.END, f"明文: {hex(plaintext)}\n")
            self.double_result.insert(tk.END, f"密钥1: {hex(key1)}, 密钥2: {hex(key2)}\n")
            self.double_result.insert(tk.END, f"双重加密结果: {hex(ciphertext)}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def double_decrypt(self):
        """双重解密"""
        try:
            ciphertext = int(self.double_plain.get(), 16)
            key1 = int(self.key1_entry.get(), 16)
            key2 = int(self.key2_entry.get(), 16)

            plaintext = self.saes.double_decrypt(ciphertext, key1, key2)

            self.double_result.delete(1.0, tk.END)
            self.double_result.insert(tk.END, f"密文: {hex(ciphertext)}\n")
            self.double_result.insert(tk.END, f"密钥1: {hex(key1)}, 密钥2: {hex(key2)}\n")
            self.double_result.insert(tk.END, f"双重解密结果: {hex(plaintext)}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def clear_double(self):
        """清空双重加密内容"""
        self.double_plain.delete(0, tk.END)
        self.key1_entry.delete(0, tk.END)
        self.key2_entry.delete(0, tk.END)
        self.double_result.delete(1.0, tk.END)

    def triple_encrypt(self):
        """三重加密"""
        try:
            plaintext = int(self.triple_plain.get(), 16)
            key1 = int(self.triple_key1.get(), 16)
            key2 = int(self.triple_key2.get(), 16)
            key3_text = self.triple_key3.get()

            if key3_text:
                key3 = int(key3_text, 16)
                ciphertext = self.saes.triple_encrypt(plaintext, key1, key2, key3)
                key_info = f"密钥1: {hex(key1)}, 密钥2: {hex(key2)}, 密钥3: {hex(key3)}"
            else:
                ciphertext = self.saes.triple_encrypt(plaintext, key1, key2)
                key_info = f"密钥1: {hex(key1)}, 密钥2: {hex(key2)}"

            self.triple_result.delete(1.0, tk.END)
            self.triple_result.insert(tk.END, f"明文: {hex(plaintext)}\n")
            self.triple_result.insert(tk.END, f"{key_info}\n")
            self.triple_result.insert(tk.END, f"三重加密结果: {hex(ciphertext)}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def triple_decrypt(self):
        """三重解密"""
        try:
            ciphertext = int(self.triple_plain.get(), 16)
            key1 = int(self.triple_key1.get(), 16)
            key2 = int(self.triple_key2.get(), 16)
            key3_text = self.triple_key3.get()

            if key3_text:
                key3 = int(key3_text, 16)
                plaintext = self.saes.triple_decrypt(ciphertext, key1, key2, key3)
                key_info = f"密钥1: {hex(key1)}, 密钥2: {hex(key2)}, 密钥3: {hex(key3)}"
            else:
                plaintext = self.saes.triple_decrypt(ciphertext, key1, key2)
                key_info = f"密钥1: {hex(key1)}, 密钥2: {hex(key2)}"

            self.triple_result.delete(1.0, tk.END)
            self.triple_result.insert(tk.END, f"密文: {hex(ciphertext)}\n")
            self.triple_result.insert(tk.END, f"{key_info}\n")
            self.triple_result.insert(tk.END, f"三重解密结果: {hex(plaintext)}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的16位十六进制数")

    def clear_triple(self):
        """清空三重加密内容"""
        self.triple_plain.delete(0, tk.END)
        self.triple_key1.delete(0, tk.END)
        self.triple_key2.delete(0, tk.END)
        self.triple_key3.delete(0, tk.END)
        self.triple_result.delete(1.0, tk.END)

    def cbc_encrypt(self):
        """CBC模式加密"""
        try:
            plain_text = self.cbc_plain.get().strip()
            if not plain_text:
                messagebox.showwarning("输入错误", "请输入明文块")
                return

            plain_blocks = [int(x, 16) for x in plain_text.split()]
            key = int(self.cbc_key.get(), 16)
            iv = int(self.cbc_iv.get(), 16)

            cipher_blocks = self.saes.cbc_encrypt(plain_blocks, key, iv)

            self.cbc_result.delete(1.0, tk.END)
            self.cbc_result.insert(tk.END, f"明文块: {[hex(x) for x in plain_blocks]}\n")
            self.cbc_result.insert(tk.END, f"密钥: {hex(key)}\n")
            self.cbc_result.insert(tk.END, f"初始向量: {hex(iv)}\n")
            self.cbc_result.insert(tk.END, f"CBC加密结果: {[hex(x) for x in cipher_blocks]}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的十六进制数")

    def cbc_decrypt(self):
        """CBC模式解密"""
        try:
            cipher_text = self.cbc_plain.get().strip()
            if not cipher_text:
                messagebox.showwarning("输入错误", "请输入密文块")
                return

            cipher_blocks = [int(x, 16) for x in cipher_text.split()]
            key = int(self.cbc_key.get(), 16)
            iv = int(self.cbc_iv.get(), 16)

            plain_blocks = self.saes.cbc_decrypt(cipher_blocks, key, iv)

            self.cbc_result.delete(1.0, tk.END)
            self.cbc_result.insert(tk.END, f"密文块: {[hex(x) for x in cipher_blocks]}\n")
            self.cbc_result.insert(tk.END, f"密钥: {hex(key)}\n")
            self.cbc_result.insert(tk.END, f"初始向量: {hex(iv)}\n")
            self.cbc_result.insert(tk.END, f"CBC解密结果: {[hex(x) for x in plain_blocks]}\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的十六进制数")

    def cbc_tamper_test(self):
        """CBC篡改测试"""
        try:
            plain_text = self.cbc_plain.get().strip()
            if not plain_text:
                messagebox.showwarning("输入错误", "请输入明文块")
                return

            plain_blocks = [int(x, 16) for x in plain_text.split()]
            key = int(self.cbc_key.get(), 16)
            iv = int(self.cbc_iv.get(), 16)

            # 正常加密
            cipher_blocks = self.saes.cbc_encrypt(plain_blocks, key, iv)

            # 篡改第一个密文块
            tampered_cipher = cipher_blocks.copy()
            if len(tampered_cipher) > 0:
                tampered_cipher[0] ^= 0x0F0F  # 篡改部分比特

            # 解密被篡改的密文
            tampered_plain = self.saes.cbc_decrypt(tampered_cipher, key, iv)

            self.cbc_result.delete(1.0, tk.END)
            self.cbc_result.insert(tk.END, "=== CBC模式篡改测试 ===\n\n")
            self.cbc_result.insert(tk.END, f"原始明文: {[hex(x) for x in plain_blocks]}\n")
            self.cbc_result.insert(tk.END, f"正常密文: {[hex(x) for x in cipher_blocks]}\n")
            self.cbc_result.insert(tk.END, f"篡改后密文: {[hex(x) for x in tampered_cipher]}\n")
            self.cbc_result.insert(tk.END, f"解密结果: {[hex(x) for x in tampered_plain]}\n\n")
            self.cbc_result.insert(tk.END, "注意：CBC模式下，一个密文块的错误会影响该块和下一块的解密！\n")

        except ValueError as e:
            messagebox.showerror("输入错误", "请输入有效的十六进制数")

    def clear_tab5(self):
        """清空第5关内容"""
        self.cbc_plain.delete(0, tk.END)
        self.cbc_key.delete(0, tk.END)
        self.cbc_iv.delete(0, tk.END)
        self.cbc_result.delete(1.0, tk.END)


if __name__ == "__main__":
    root = tk.Tk()
    app = SAESGUI(root)
    root.mainloop()