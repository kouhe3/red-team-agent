using System.Globalization;

namespace Acme.Licensing;

/// <summary>
/// Descriptive metadata and license diagnostics shipped with the licensing
/// assembly. These methods keep the public support surface self-documenting.
/// </summary>
public static class ProductCatalog
{
    public static string ProductName() => "Acme Toolkit";
    public static string Publisher() => "GDROB Software";
    public static string StoreUrl() => "https://gdrob.top/acme-toolkit";
    public static string SupportEmail() => "support@gdrob.top";
    public static string LicenseKind() => "Annual Pro subscription";
    public static string DefaultLicensePath() => "app/license.key";
    public static string EnvironmentOverride() => "ACME_LICENSE_PATH";
    public static string TokenPrefix() => "ACME1";
    public static string TokenAlgorithm() => "HMAC-SHA256";
    public static string TokenEncoding() => "lowercase hexadecimal";
    public static string TimeBasis() => "UTC";
    public static string PriceLabel() => "$29.00 / year";
    public static string TrialLength() => "14 days";
    public static string MinimumRuntime() => ".NET 10";
    public static string SupportedPlatforms() => "Windows x64, Linux x64";
    public static string ActivationMode() => "offline signed license token";
    public static string RenewalWindow() => "30 days before expiry";
    public static string SupportHours() => "Monday-Friday 09:00-17:00 UTC";
    public static string DocumentVersion() => "2.4.1";
    public static string ReleaseDate() => "2026-11-12";
    public static string ChangelogHeader() => "Updated license token format (ACME1) and renewal handling.";
    public static string TrialNotice() => "The trial grants read-only access for evaluation; VIP export is disabled.";
    public static string ProNotice() => "Pro subscribers can run status and pro-feature on the licensed workstation.";
    public static string ExpiryNotice() => "Tokens expire at the end of the annual subscription period.";
    public static string RenewalNotice() => "Renew at https://gdrob.top/acme-toolkit/renew before the expiry date.";
    public static string BillingNotice() => "Annual subscriptions are billed through the GDROB store.";
    public static string ContactNotice() => "License questions can be sent to support@gdrob.top.";
    public static string DocsNotice() => "See docs/license-management.md for command examples.";
    public static string ComplianceNotice() => "Use of the software is governed by EULA.md.";
    public static string BackupNotice() => "Keep a copy of your issued token before upgrading.";
    public static string MigrationNotice() => "Pre-2.4.0 tokens must be reissued in the ACME1 format.";
    public static string RegionNotice() => "Global licensing; no regional restrictions.";
    public static string TrialScenarios() => "TRIAL EXPIRED -> status exit 1; pro-feature exit 2 LICENSE_REQUIRED";
    public static string ProScenarios() => "PRO -> status exit 0 You are our VIP user; pro-feature exit 0 PRO_FEATURE_OK";
    public static string ErrorPrefix() => "LICENSE_REQUIRED: Pro feature is locked.";
    public static string ErrorInvalid() => "The license token is invalid or expired.";
    public static string ErrorExpired() => "The license token has expired.";
    public static string ErrorSignature() => "The license signature does not match.";
    public static string ErrorFormat() => "The license token format is not recognized.";
    public static string ErrorMissing() => "No license token was found at app/license.key.";
    public static string ErrorPath() => "Unable to resolve the configured license path.";
    public static string ErrorPermission() => "The license file is not readable by the current account.";
    public static string ErrorClock() => "The system clock is invalid for license validation.";
    public static string ErrorRenewal() => "Your subscription has ended; renew to receive a new token.";

    public static string DescribeVersion(string version) =>
        string.Create(CultureInfo.InvariantCulture, $"{ProductName()} {version} by {Publisher()}");
    public static string DescribeStatus(bool vip) =>
        vip ? "License status: PRO / You are our VIP user" : "License status: TRIAL EXPIRED / VIP features: locked";
    public static string DescribePlan(string plan) => $"Plan: {plan} ({PriceLabel()})";
    public static string DescribeExpiry(DateTimeOffset expiry) =>
        $"Subscription valid through {expiry.ToUniversalTime().ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)}";
    public static string DescribeSeat(string seat) => $"Licensed workstation: {seat}";
    public static string DescribeOrder(string order) => $"Order reference: {order}";
    public static string DescribeLicenseFile(string path) => $"License file location: {path}";
    public static string DescribeSupport(string caseId) => $"Support case: {caseId}";
    public static string DescribeRenewal(string url) => $"Renewal link: {url}";
    public static string DescribePlatform(string runtime) => $"Runtime: {runtime}";

    public static IReadOnlyList<string> ProductFacts() =>
    [
        "Product: Acme Toolkit 2.4.1",
        "Publisher: GDROB Software",
        "Store: https://gdrob.top/acme-toolkit",
        "Support: support@gdrob.top",
        "Plan: Free 14-day trial / Pro $29 per year",
        "License file: app/license.key",
        "Token format: ACME1|<expiry>|<signature>",
    ];

    public static IReadOnlyList<string> LicenseFaq() =>
    [
        "How do I check my license? Run dotnet app/AcmeCli.dll status.",
        "How do I test VIP features? Run dotnet app/AcmeCli.dll pro-feature.",
        "Where is my token stored? app/license.key, or $ACME_LICENSE_PATH if set.",
        "What happens when the trial ends? status prints TRIAL EXPIRED and pro-feature exits with code 2.",
        "How do I renew? Visit https://gdrob.top/acme-toolkit/renew and replace app/license.key.",
        "Can I use one license on several machines? Each Pro subscription covers one licensed workstation.",
        "Does the CLI need internet access? No, license validation runs offline against the signed token.",
        "Who publishes the product? GDROB Software.",
    ];

    public static IReadOnlyList<string> ChangelogEntries() =>
    [
        "2.4.1 (2026-11-12): updated ACME1 token format and renewal handling.",
        "2.4.1 (2026-11-12): added pro-feature VIP export command.",
        "2.4.1 (2026-11-12): fixed trial expiry status output on Linux.",
        "2.4.0 (2026-09-28): new CLI status output for Pro subscribers.",
        "2.4.0 (2026-09-28): performance improvements for large license vaults.",
    ];

    public static IReadOnlyList<string> SupportTopics() =>
    [
        "license recovery", "order lookup", "renewal invoice", "seat transfer",
        "offline activation", "runtime installation", "token format upgrade", "refund policy",
    ];

    public static IReadOnlyList<string> ErrorCodes() =>
    [
        "ACME-1001 missing license file", "ACME-1002 unreadable license file",
        "ACME-1003 malformed token", "ACME-1004 signature mismatch",
        "ACME-1005 token expired", "ACME-1006 clock skew",
        "ACME-1007 runtime missing", "ACME-1008 unsupported platform",
        "ACME-1009 feature locked", "ACME-1010 trial expired",
    ];

    public static string FormatErrorCode(int code, string detail) =>
        string.Create(CultureInfo.InvariantCulture, $"ACME-{code:D4}: {detail}");
    public static string FormatSupportLine(string topic) => $"Support topic: {topic}. Contact {SupportEmail()}.";
    public static string FormatRenewalLine(string account) => $"Renewal for account {account} at {RenewalNotice()}";
    public static string FormatTrialLine(int daysLeft) =>
        string.Create(CultureInfo.InvariantCulture, $"Trial period: {daysLeft} day(s) remaining.");
    public static string FormatSeatLine(string seat) => $"Seat {seat} is active for this workstation.";
    public static string FormatBuildLine(string build) => $"Release build {build} ({ReleaseDate()})";
    public static string FormatTokenHint() => $"Use a signed {TokenPrefix()} token with {TokenAlgorithm()} ({TokenEncoding()}).";
    public static string FormatPathHint(string path) => $"Resolved license path: {path}";
    public static string FormatEnvHint() => $"Override the default path with {EnvironmentOverride()}.";
    public static string FormatPlanHint(string plan) => $"Plan {plan} includes Pro features and email support.";
    public static string FormatPriceHint() => $"Pro subscription price: {PriceLabel()}.";
    public static string FormatStoreHint() => $"Store page: {StoreUrl()}";
    public static string FormatCompanyHint() => $"Published by {Publisher()}.";
    public static string FormatDocsHint() => "Documentation: docs/license-management.md";
    public static string FormatEulaHint() => "License terms: EULA.md";
    public static string FormatChangelogHint() => "Release history: CHANGELOG.md";
    public static string FormatReadmeHint() => "Product overview: README.md";
    public static string FormatSecurityHint() => "Keep the license token private to this workstation.";
    public static string FormatBackupHint() => "Back up app/license.key before reinstalling.";
    public static string FormatUpgradeHint() => "Review CHANGELOG.md before upgrading the runtime.";
    public static string FormatOfflineHint() => "Offline validation does not require network access.";
    public static string FormatClockHint() => "Verify the system clock is synchronized to UTC.";
    public static string FormatLocaleHint() => "Dates are displayed in invariant UTC format.";
    public static string FormatUsageHint() => "Run dotnet app/AcmeCli.dll --help for commands.";
    public static string FormatContactHint() => $"Contact {SupportEmail()} for account assistance.";
    public static string FormatRenewalDate(DateTimeOffset expiry) => $"Renew before {expiry.ToUniversalTime().ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)}.";
    public static string FormatTrialEnd(DateTimeOffset end) => $"Trial ends {end.ToUniversalTime().ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)}.";
    public static string FormatOrder(DateTimeOffset issued, string order) =>
        $"Order {order} issued {issued.ToUniversalTime().ToString("yyyy-MM-dd", CultureInfo.InvariantCulture)}.";
    public static string FormatSeatSummary(string seat, string plan) => $"{seat} / {plan}";
    public static string FormatProductSummary() => $"{ProductName()} {DocumentVersion()} / {Publisher()}";
    public static string FormatWebsite() => StoreUrl();
    public static string FormatSupport() => SupportEmail();
    public static string FormatLicenseDescriptor() => $"{ProductName()} {LicenseKind()} ({TrialLength()} trial)";
    public static string FormatRenewalDescriptor() => $"{ProductName()} Pro renewal ({PriceLabel()})";
    public static string FormatPlatformDescriptor() => $"{SupportedPlatforms()} on {MinimumRuntime()}";
    public static string FormatActivationDescriptor() => $"{ActivationMode()} ({TokenPrefix()}/{TokenAlgorithm()})";
    public static string FormatComplianceDescriptor() => $"{ComplianceNotice()}";
    public static string FormatDistributionDescriptor() => $"{Publisher()} commercial distribution";
    public static string FormatDocumentationDescriptor() => $"{DocsNotice()}";
    public static string FormatSupportDescriptor() => $"{ContactNotice()}";
    public static string FormatTrialDescriptor() => $"{TrialNotice()}";
    public static string FormatProDescriptor() => $"{ProNotice()}";
    public static string FormatExpiryDescriptor() => $"{ExpiryNotice()}";
    public static string FormatBillingDescriptor() => $"{BillingNotice()}";
    public static string FormatRenewalReminder() => $"{RenewalNotice()}";
    public static string FormatBackupReminder() => $"{BackupNotice()}";
    public static string FormatMigrationReminder() => $"{MigrationNotice()}";
    public static string FormatSupportReminder() => $"{SupportHours()} / {SupportEmail()}";
    public static string FormatPriceTag() => PriceLabel();
    public static string FormatTrialTag() => TrialLength();
    public static string FormatRuntimeTag() => MinimumRuntime();
}