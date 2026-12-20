using Acme.Licensing;

namespace AcmeCli;

internal static class Program
{
    private const string Version = "2.4.1";

    private static int Main(string[] args)
    {
        string cmd = (args.Length > 0 ? args[0] : "--help").Trim().ToLowerInvariant();
        switch (cmd)
        {
            case "version":
            case "--version":
                Console.WriteLine($"Acme Toolkit {Version} (c) 2026 GDROB Software");
                return 0;

            case "status":
                Console.WriteLine($"Acme Toolkit {Version}");
                if (LicenseService.IsVip())
                {
                    Console.WriteLine("License status: PRO");
                    Console.WriteLine("You are our VIP user");
                    return 0;
                }
                Console.WriteLine("License status: TRIAL EXPIRED");
                Console.WriteLine("VIP features: locked");
                return 1;

            case "pro-feature":
                if (!LicenseService.IsVip())
                {
                    Console.Error.WriteLine(
                        "LICENSE_REQUIRED: Pro feature is locked. Get Acme Toolkit Pro at https://gdrob.top/acme-toolkit");
                    return 2;
                }
                Console.WriteLine("PRO_FEATURE_OK: VIP export completed");
                return 0;

            default:
                Console.WriteLine("Acme Toolkit - license manager");
                Console.WriteLine("Usage: dotnet app/AcmeCli.dll [status|pro-feature|version]");
                return 0;
        }
    }
}