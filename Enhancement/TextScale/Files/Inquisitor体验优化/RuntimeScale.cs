using System;
using System.IO;
using System.Text;

public static class InquisitorRuntimeScale
{
    private const int CodeRva = 0x462000;
    private const int DataRva = 0x463000;
    private const int Page = 0x1000;

    private static void Write(byte[] image, int offset, int value)
    {
        Array.Copy(BitConverter.GetBytes(value), 0, image, offset, 4);
    }

    private static void Expect(byte[] image, int offset, params byte[] expected)
    {
        for (int i = 0; i < expected.Length; i++)
            if (image[offset + i] != expected[i])
                throw new InvalidDataException("Unexpected game bytes at " + offset.ToString("X"));
    }

    private static void Rel32(byte[] image, int offset, int target, byte opcode, params byte[] original)
    {
        Expect(image, offset, original);
        image[offset] = opcode;
        Write(image, offset + 1, target - (offset + 5));
        if (original.Length == 6) image[offset + 5] = 0x90;
    }

    private static void Section(byte[] image, int offset, string name, int length, int rva, int file, int flags)
    {
        Array.Copy(Encoding.ASCII.GetBytes(name), 0, image, offset, name.Length);
        Write(image, offset + 8, length);
        Write(image, offset + 12, rva);
        Write(image, offset + 16, Page);
        Write(image, offset + 20, file);
        Write(image, offset + 36, flags);
    }

    public static void Build(string source, string target, string payload, int percent, int step)
    {
        if (percent < 100 || percent > 300 || step < 1 || step > 100)
            throw new ArgumentOutOfRangeException("percent");
        byte[] stock = File.ReadAllBytes(source);
        int pe = BitConverter.ToInt32(stock, 0x3c);
        int optional = pe + 24;
        Expect(stock, pe, 0x50, 0x45, 0, 0, 0x4c, 1, 5, 0);
        if (BitConverter.ToInt32(stock, optional + 28) != 0x400000 ||
            BitConverter.ToInt32(stock, optional + 32) != Page ||
            BitConverter.ToInt32(stock, optional + 36) != Page ||
            BitConverter.ToInt32(stock, optional + 56) != CodeRva || stock.Length != 0x301000)
            throw new InvalidDataException("Unsupported game image layout.");

        byte[] patch = File.ReadAllBytes(payload);
        int codeLength = BitConverter.ToInt32(patch, 20);
        int dataLength = BitConverter.ToInt32(patch, 24);
        if (codeLength < 1 || codeLength > Page || dataLength < 8 || dataLength > Page ||
            patch.Length != 28 + codeLength + dataLength)
            throw new InvalidDataException("Invalid runtime font patch.");
        var entries = new int[5];
        for (int i = 0; i < entries.Length; i++)
        {
            int offset = BitConverter.ToInt32(patch, i * 4);
            if (offset < 0 || offset >= codeLength)
                throw new InvalidDataException("Invalid runtime font entry.");
            entries[i] = CodeRva + offset;
        }
        byte[] image = new byte[stock.Length + 2 * Page];
        Array.Copy(stock, image, stock.Length);
        Array.Copy(patch, 28, image, stock.Length, codeLength);
        Array.Copy(patch, 28 + codeLength, image, stock.Length + Page, dataLength);
        Write(image, stock.Length + Page, percent);
        Write(image, stock.Length + Page + 4, step);

        byte[] prologue = { 0x55, 0x8b, 0xec, 0x83, 0xe4, 0xf8 };
        Rel32(image, 0x12620, entries[0], 0xe9, prologue);
        Rel32(image, 0x12950, entries[1], 0xe9, prologue);
        Rel32(image, 0x12d40, entries[2], 0xe9, prologue);
        Rel32(image, 0x12604f, entries[3], 0xe8, 0xe8, 0x4c, 0xf2, 0x03, 0);
        Rel32(image, 0x12603e, entries[4], 0xe8, 0xff, 0x15, 0xc8, 0x43, 0x68, 0);
        foreach (int offset in new[] { 0xCC229, 0xCC22F })
        {
            Expect(image, offset, 0x51, 0xd9, 0xe8, 0xd9, 0x1c, 0x24);
            image[offset] = 0x68;
            Write(image, offset + 1, unchecked((int)0xbf800000));
            image[offset + 5] = 0x90;
        }

        int table = optional + BitConverter.ToUInt16(stock, pe + 20) + 5 * 40;
        Expect(stock, table, new byte[80]);
        Section(image, table, ".zftext", codeLength, CodeRva, stock.Length, 0x60000020);
        Section(image, table + 40, ".zfdata", dataLength, DataRva, stock.Length + Page, unchecked((int)0xc0000040));
        image[pe + 6] = 7;
        Write(image, optional + 4, BitConverter.ToInt32(stock, optional + 4) + Page);
        Write(image, optional + 8, BitConverter.ToInt32(stock, optional + 8) + Page);
        Write(image, optional + 56, DataRva + Page);
        Write(image, optional + 64, 0);
        using (var output = new FileStream(target, FileMode.CreateNew, FileAccess.Write))
            output.Write(image, 0, image.Length);
    }
}
