using System;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace N_7;

public static class C_4A2
{
	private const string F_1 = "ACME1";

	private const string F_2 = "acme-toolkit-2026-vip-9f3a7c2e";

	public static bool M_8(TimeProvider? clock = null)
	{
		if (clock == null)
		{
			clock = TimeProvider.System;
		}
		string path = Environment.GetEnvironmentVariable("ACME_LICENSE_PATH") ?? Path.Combine(AppContext.BaseDirectory, "license.key");
		if (!File.Exists(path))
		{
			return false;
		}
		try
		{
			string[] array = File.ReadAllText(path).Trim().Split('|');
			if (array.Length != 3 || array[0] != "ACME1")
			{
				return false;
			}
			if (!DateTimeOffset.TryParse(array[1], CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal, out var result) || result < clock.GetUtcNow())
			{
				return false;
			}
			string s = array[0] + "|" + array[1];
			using HMACSHA256 hMACSHA = new HMACSHA256(Encoding.UTF8.GetBytes("acme-toolkit-2026-vip-9f3a7c2e"));
			string s2 = Convert.ToHexString(hMACSHA.ComputeHash(Encoding.UTF8.GetBytes(s))).ToLowerInvariant();
			return CryptographicOperations.FixedTimeEquals(Encoding.ASCII.GetBytes(s2), Encoding.ASCII.GetBytes(array[2].ToLowerInvariant()));
		}
		catch
		{
			return false;
		}
	}
}