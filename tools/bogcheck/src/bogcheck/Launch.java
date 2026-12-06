package bogcheck;

import java.io.File;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.security.AccessController;
import java.security.PrivilegedAction;
import java.util.ArrayList;
import java.util.List;

/**
 * Tiny NRE entry point with no compile-time Baja dependency.
 * Lives alone on the boot classpath. After NRE boots it locates the
 * Niagara module ClassLoader, then loads BogCheck from a regular jar.
 *
 *   nre -@Xbootclasspath/a:launch.jar bogcheck.Launch C:\path\bogcheck.jar fileOrDir...
 */
public final class Launch
{
  public static void main(String[] args) throws Exception
  {
    if (args == null || args.length < 2)
    {
      System.err.println("usage: Launch <bogcheck.jar> <file.bog|dir> [file.bog|dir...]");
      System.exit(2);
      return;
    }

    File jar = new File(args[0]);
    if (!jar.isFile())
    {
      System.err.println("ERROR: bogcheck jar not found: " + jar.getAbsolutePath());
      System.exit(2);
      return;
    }

    ClassLoader niagara = findNiagaraClassLoader();
    if (niagara == null)
    {
      System.err.println("ERROR: could not find a ClassLoader that can load javax.baja.io.ValueDocDecoder");
      System.exit(2);
      return;
    }

    System.err.println("INFO [bogcheck] using ClassLoader " + niagara);
    URLClassLoader child = new PrivilegedLoader(new URL[] { jar.toURI().toURL() }, niagara);
    Class cls = child.loadClass("bogcheck.BogCheck");
    System.setProperty("bogcheck.noSystemExit", "true");
    Method main = cls.getMethod("main", new Class[] { String[].class });
    String[] pass = new String[args.length - 1];
    System.arraycopy(args, 1, pass, 0, pass.length);
    try
    {
      main.invoke(null, new Object[] { pass });
    }
    catch (java.lang.reflect.InvocationTargetException ite)
    {
      Throwable c = ite.getCause() != null ? ite.getCause() : ite;
      if (c instanceof RuntimeException) throw (RuntimeException) c;
      if (c instanceof Error) throw (Error) c;
      throw ite;
    }
    int code = 0;
    try
    {
      Object v = cls.getField("exitCode").get(null);
      if (v instanceof Integer)
      {
        code = ((Integer) v).intValue();
      }
    }
    catch (Throwable ignore) {}
    try
    {
      System.exit(code);
    }
    catch (Throwable t)
    {
      System.err.println("INFO [bogcheck] System.exit blocked (" + t + "), calling halt");
      System.err.flush();
      Runtime.getRuntime().halt(code);
    }
  }

  static ClassLoader findNiagaraClassLoader()
  {
    List loaders = new ArrayList();
    add(loaders, Thread.currentThread().getContextClassLoader());
    add(loaders, Launch.class.getClassLoader());
    add(loaders, ClassLoader.getSystemClassLoader());
    collectFromCallerClass(loaders);
    collectFromSecurityManager(loaders);
    collectFromLoadedNre(loaders);

    for (int i = 0; i < loaders.size(); i++)
    {
      ClassLoader cl = (ClassLoader) loaders.get(i);
      if (canLoad(cl, "javax.baja.io.ValueDocDecoder"))
      {
        return cl;
      }
    }
    return null;
  }

  static void collectFromCallerClass(List loaders)
  {
    try
    {
      Class refl = Class.forName("sun.reflect.Reflection");
      Method m = refl.getMethod("getCallerClass", new Class[] { Integer.TYPE });
      for (int i = 0; i < 32; i++)
      {
        try
        {
          Class c = (Class) m.invoke(null, new Object[] { Integer.valueOf(i) });
          if (c != null)
          {
            add(loaders, c.getClassLoader());
          }
        }
        catch (Throwable ignore) {}
      }
    }
    catch (Throwable ignore) {}
  }

  static void collectFromSecurityManager(List loaders)
  {
    try
    {
      final SecurityManager sm = System.getSecurityManager();
      if (sm == null)
      {
        return;
      }
      Method m = SecurityManager.class.getDeclaredMethod("getClassContext", new Class[0]);
      m.setAccessible(true);
      Class[] ctx = (Class[]) m.invoke(sm, new Object[0]);
      if (ctx == null)
      {
        return;
      }
      for (int i = 0; i < ctx.length; i++)
      {
        if (ctx[i] != null)
        {
          add(loaders, ctx[i].getClassLoader());
        }
      }
    }
    catch (Throwable ignore) {}
  }

  static void collectFromLoadedNre(List loaders)
  {
    // If we can already see com.tridium.sys.Nre, use its loader.
    try
    {
      Class nre = Class.forName("com.tridium.sys.Nre");
      add(loaders, nre.getClassLoader());
    }
    catch (Throwable ignore) {}

    try
    {
      Method m = ClassLoader.class.getDeclaredMethod("findLoadedClass", new Class[] { String.class });
      m.setAccessible(true);
      List bases = new ArrayList();
      add(bases, ClassLoader.getSystemClassLoader());
      add(bases, Launch.class.getClassLoader());
      add(bases, Thread.currentThread().getContextClassLoader());
      String[] names = new String[] {
        "com.tridium.sys.Nre",
        "javax.baja.sys.Sys",
        "javax.baja.io.ValueDocDecoder",
        "com.tridium.sys.module.ModuleManager"
      };
      for (int i = 0; i < bases.size(); i++)
      {
        ClassLoader cl = (ClassLoader) bases.get(i);
        ClassLoader walk = cl;
        while (walk != null)
        {
          for (int n = 0; n < names.length; n++)
          {
            try
            {
              Class c = (Class) m.invoke(walk, new Object[] { names[n] });
              if (c != null)
              {
                add(loaders, c.getClassLoader());
                add(loaders, walk);
              }
            }
            catch (Throwable ignore) {}
          }
          try { walk = walk.getParent(); } catch (Throwable t) { break; }
        }
      }
    }
    catch (Throwable ignore) {}
  }

  static void add(List loaders, ClassLoader cl)
  {
    while (cl != null)
    {
      if (!loaders.contains(cl))
      {
        loaders.add(cl);
      }
      try { cl = cl.getParent(); } catch (Throwable t) { break; }
    }
  }

  static boolean canLoad(ClassLoader cl, String name)
  {
    try
    {
      Class.forName(name, false, cl);
      return true;
    }
    catch (Throwable t)
    {
      return false;
    }
  }

  static final class PrivilegedLoader extends URLClassLoader
  {
    PrivilegedLoader(URL[] urls, ClassLoader parent)
    {
      super(urls, parent);
    }

    protected java.security.PermissionCollection getPermissions(java.security.CodeSource codesource)
    {
      java.security.Permissions perms = new java.security.Permissions();
      perms.add(new java.security.AllPermission());
      return perms;
    }
  }
}
