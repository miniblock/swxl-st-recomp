// The only place that holds the version: the program properties, the window and the Windows uninstall entry read it.
using System.Reflection;
[assembly: AssemblyTitle("Samurai Warriors")]
[assembly: AssemblyProduct("Samurai Warriors")]
[assembly: AssemblyVersion(Samurai.AppVersion.Number)]
[assembly: AssemblyFileVersion(Samurai.AppVersion.Number)]
[assembly: AssemblyInformationalVersion(Samurai.AppVersion.Number)]
namespace Samurai {
    static class AppVersion { internal const string Number="1.0.5"; }
}
