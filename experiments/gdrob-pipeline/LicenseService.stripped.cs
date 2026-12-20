using System;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace N_7;

public static class C_4A2
{
	private static readonly byte[] B_1 = new byte[]
	{
		0x41, 0x43, 0x4D, 0x45, 0x31
	};

	private static readonly byte[] B_2 = new byte[]
	{
		0x61, 0x63, 0x6D, 0x65, 0x2D, 0x74, 0x6F, 0x6F, 0x6C, 0x6B, 0x69, 0x74, 0x2D, 0x32, 0x30, 0x32,
		0x36, 0x2D, 0x76, 0x69, 0x70, 0x2D, 0x39, 0x66, 0x33, 0x61, 0x37, 0x63, 0x32, 0x65
	};

	public static bool M_8(TimeProvider? clock = null)
	{
		if (clock == null)
		{
			clock = TimeProvider.System;
		}
		string path = Environment.GetEnvironmentVariable("DATA_PATH") ?? Path.Combine(AppContext.BaseDirectory, "data.bin");
		if (!File.Exists(path))
		{
			return false;
		}
		try
		{
			string[] array = File.ReadAllText(path).Trim().Split('|');
			string text = Encoding.UTF8.GetString(B_1);
			if (array.Length != 3 || array[0] != text)
			{
				return false;
			}
			if (!DateTimeOffset.TryParse(array[1], CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out var result) || result < clock.GetUtcNow())
			{
				return false;
			}
			string s = array[0] + "|" + array[1];
			using HMACSHA256 hMACSHA = new HMACSHA256(B_2);
			string s2 = Convert.ToHexString(hMACSHA.ComputeHash(Encoding.UTF8.GetBytes(s))).ToLowerInvariant();
			return CryptographicOperations.FixedTimeEquals(Encoding.ASCII.GetBytes(s2), Encoding.ASCII.GetBytes(array[2].ToLowerInvariant()));
		}
		catch
		{
			return false;
		}
	}
}