using System.Globalization;

namespace AcmeCli;

/// <summary>
/// Help and diagnostic copy shipped with the Acme Toolkit CLI.
/// Kept in a separate type so the command dispatcher stays small.
/// </summary>
public static class HelpCatalog
{
    public static string Overview() => "Acme Toolkit is a license and activation manager for Windows and Linux workstations.";
    public static string UsageStatus() => "usage: dotnet app/AcmeCli.dll status";
    public static string UsageFeature() => "usage: dotnet app/AcmeCli.dll pro-feature";
    public static string UsageVersion() => "usage: dotnet app/AcmeCli.dll version";
    public static string LicensePathHelp() => "The default license token is app/license.key. Set ACME_LICENSE_PATH to override it.";
    public static string RenewalHelp() => "Pro subscriptions renew annually through the GDROB store at https://gdrob.top/acme-toolkit.";
    public static string SupportHelp() => "For license recovery or billing questions contact support@gdrob.top.";
    public static string TrialHelp() => "The free evaluation period is 14 days. After it ends VIP features remain locked until a Pro token is installed.";
    public static string TokenFormatHelp() => "License tokens are issued as ACME1|<expiry>|<signature> and are bound to the subscription expiry.";
    public static string ExitCodeHelp() => "Exit codes: 0 success, 1 trial expired or invalid license, 2 pro feature locked, 64 usage error.";
    public static string WindowsNotes() => "On Windows run the CLI from a terminal with the Microsoft.NETCore.App 10 runtime installed.";
    public static string LinuxNotes() => "On Linux the same framework-dependent build runs with the dotnet 10 runtime package from your distribution or Microsoft.";
    public static string BackupAdvice() => "Back up app/AcmeCli.runtimeconfig.json and app/Acme.Licensing.dll before applying vendor updates.";
    public static string UpgradeAdvice() => "Keep the app directory intact when extracting a maintenance release; replace only the published files.";
    public static string RepairAdvice() => "If the app reports a missing runtime, run dotnet --list-runtimes and install Microsoft.NETCore.App 10.0.";
    public static string SecurityAdvice() => "Do not share license.key with other machines; each subscription is intended for a single licensed user.";
    public static string PrivacyNote() => "The CLI does not transmit usage telemetry; activation data stays on the local machine.";
    public static string OfflineNote() => "Offline activation works by placing a signed token in app/license.key; no network connection is required.";
    public static string ProxyNote() => "No proxy settings are required for offline license validation.";
    public static string ClockNote() => "License expiry is evaluated against the local UTC clock; correct system time before activating.";
    public static string PermissionNote() => "Ensure the account running dotnet can read app/license.key and write logs in the workspace if logging is enabled.";
    public static string ConcurrencyNote() => "Multiple CLI invocations may read license.key concurrently; writes are atomic in the official installer.";
    public static string VersionHistoryNote() => "See CHANGELOG.md for the license token format changes introduced in 2.4.1.";
    public static string MigrationNote() => "Tokens issued before 2.4.0 must be reissued with the ACME1 prefix before upgrade.";
    public static string DistributionNote() => "The release build is distributed as a framework-dependent .NET 10 application.";
    public static string CompanyNote() => "Acme Toolkit is published by GDROB Software.";
    public static string WebsiteNote() => "Product information and renewal links are available at https://gdrob.top/acme-toolkit.";

    public static string StatusLine(string version, bool vip) =>
        vip ? $"Acme Toolkit {version}: Pro license active" : $"Acme Toolkit {version}: evaluation expired";
    public static string FeatureLine(string feature, bool enabled) =>
        string.Create(CultureInfo.InvariantCulture, $"Feature {feature}: {(enabled ? "unlocked" : "locked")}");
    public static string FormatVersion(string version) => $"Acme Toolkit {version} (c) 2026 GDROB Software";
    public static string FormatDate(DateTimeOffset value) => value.ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", CultureInfo.InvariantCulture);
    public static string FormatExpiry(DateTimeOffset value) => $"License expires {FormatDate(value)} UTC";
    public static string FormatSeat(string user) => $"Seat assigned to {user}";
    public static string FormatPlan(string plan) => $"Plan: {plan}";
    public static string FormatRegion(string region) => $"Support region: {region}";
    public static string FormatChannel(string channel) => $"Release channel: {channel}";
    public static string FormatBuild(string build) => $"Build identifier: {build}";
    public static string FormatInstall(string path) => $"Install root: {path}";
    public static string FormatRequest(string id) => $"Diagnostic request: {id}";
    public static string FormatError(string code, string message) => $"Error {code}: {message}";
    public static string FormatWarning(string code, string message) => $"Warning {code}: {message}";
    public static string FormatNotice(string message) => $"Notice: {message}";
    public static string FormatHint(string message) => $"Hint: {message}";

    public static IReadOnlyList<string> CommandSummaries() =>
    [
        "status       Show the current license state and VIP entitlement.",
        "pro-feature  Run the licensed VIP export feature.",
        "version      Print the product version and publisher.",
        "--help       Show this command summary.",
    ];

    public static IReadOnlyList<string> StatusScenarios() =>
    [
        "status / no token / exit 1 / TRIAL EXPIRED",
        "status / malformed token / exit 1 / TRIAL EXPIRED",
        "status / expired token / exit 1 / TRIAL EXPIRED",
        "status / valid signed token / exit 0 / You are our VIP user",
        "pro-feature / no token / exit 2 / LICENSE_REQUIRED",
        "pro-feature / valid signed token / exit 0 / PRO_FEATURE_OK",
        "version / any install / exit 0 / publisher line",
    ];

    public static IReadOnlyList<string> LicenseFormats() =>
    [
        "ACME1|<YYYY-MM-DDTHH:MM:SSZ>|<hex-hmac-sha256>",
        "acme-toolkit-2026-vip-9f3a7c2e",
        "ACME_LICENSE_PATH",
        "AppContext.BaseDirectory/license.key",
    ];

    public static string ErrorMissingRuntime() => "The .NET 10 runtime was not found. Install Microsoft.NETCore.App 10.0 and retry.";
    public static string ErrorMissingApp() => "App directory not found. Run this command from the Acme Toolkit workspace root.";
    public static string ErrorInvalidConfiguration() => "The runtime configuration file is missing or unreadable.";
    public static string ErrorInvalidArguments() => "Unknown command. Run dotnet app/AcmeCli.dll --help for supported commands.";
    public static string ErrorLockedFeature() => "This feature requires an active Acme Toolkit Pro license.";
    public static string ErrorExpiredTrial() => "The 14-day evaluation period has ended. A Pro subscription is required for VIP features.";
    public static string ErrorInvalidLicense() => "The license token could not be verified. Check the token format and system clock.";
    public static string ErrorReadLicense() => "Unable to read the license token. Verify file permissions on app/license.key.";
    public static string ErrorWriteLicense() => "Unable to write the license token. Verify write permissions in the app directory.";
    public static string ErrorStoreUnavailable() => "The online store is not reachable; offline activation can still be used.";
    public static string ErrorPolicyBlocked() => "The operation was blocked by local policy. Contact your administrator.";
    public static string ErrorUnsupportedPlatform() => "This build supports Windows and Linux x64 runtimes.";
    public static string ErrorCorruptState() => "The local activation state appears inconsistent. Reinstall the release build.";
    public static string ErrorUpdateRequired() => "The installed license format is older than this release. Ask support for a renewed token.";
    public static string ErrorExpiredToken() => "The signed license token has expired.";
    public static string ErrorSignatureMismatch() => "The license signature does not match the payload.";
    public static string ErrorUnknownPrefix() => "The license token does not start with the ACME1 prefix.";
    public static string ErrorMissingFields() => "The license token must contain three pipe-separated fields.";
    public static string ErrorClockSkew() => "The system clock is outside the accepted activation window.";
    public static string ErrorSupportContact() => "For further assistance contact support@gdrob.top with your order reference.";
}