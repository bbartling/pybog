package bogcheck;

import java.io.File;
import java.io.PrintStream;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.logging.Handler;
import java.util.logging.Level;
import java.util.logging.LogRecord;
import java.util.logging.Logger;

import javax.baja.io.ValueDocDecoder;
import javax.baja.naming.BOrd;
import javax.baja.sys.BComponent;
import javax.baja.sys.BComplex;
import javax.baja.sys.BLink;
import javax.baja.sys.BValue;
import javax.baja.sys.LinkCheck;
import javax.baja.sys.Property;
import javax.baja.sys.Slot;
import javax.baja.sys.Type;

/**
 * Headless Niagara .bog checker. Load a Baja Object Graph with the real
 * ValueDocDecoder (and therefore the real kitControl/control types), then
 * report unknown types, unresolved links, and missing/incompatible slots.
 *
 * Run under nre, for example:
 *   nre -@Xbootclasspath/a:bogcheck.jar bogcheck.BogCheck file.bog
 */
public final class BogCheck
{
  public static void main(String[] args)
  {
    if (args == null || args.length == 0 ||
        "-h".equals(args[0]) || "-help".equals(args[0]) || "--help".equals(args[0]))
    {
      System.out.println("usage: BogCheck <file.bog|dir> [file.bog|dir...]");
      System.exit(2);
      return;
    }

    List files = new ArrayList();
    for (int i = 0; i < args.length; i++)
    {
      collectBogs(new File(args[i]), files);
    }
    if (files.isEmpty())
    {
      System.err.println("ERROR: no .bog files found");
      System.exit(2);
      return;
    }

    int failed = 0;
    int passed = 0;
    System.out.println("RUNTIME  baja=" + bajaVersion() +
        "  java=" + System.getProperty("java.version"));
    for (int i = 0; i < files.size(); i++)
    {
      File bog = (File) files.get(i);
      Result result = check(bog);
      printResult(System.out, result);
      if (result.ok())
      {
        passed++;
      }
      else
      {
        failed++;
      }
    }

    System.out.println();
    System.out.println("SUMMARY  files=" + files.size() +
        "  passed=" + passed + "  failed=" + failed);
    int code = failed == 0 ? 0 : 1;
    System.err.println("BOGCHECK_DONE exit=" + code);
    System.err.flush();
    System.out.flush();
    exitCode = code;
    if (!Boolean.getBoolean("bogcheck.noSystemExit"))
    {
      System.exit(code);
    }
  }

  public static int exitCode = 0;

  static void collectBogs(File path, List out)
  {
    if (path == null)
    {
      return;
    }
    if (path.isDirectory())
    {
      File[] kids = path.listFiles();
      if (kids == null)
      {
        return;
      }
      // stable order
      java.util.Arrays.sort(kids);
      for (int i = 0; i < kids.length; i++)
      {
        collectBogs(kids[i], out);
      }
      return;
    }
    if (path.isFile() && path.getName().toLowerCase().endsWith(".bog"))
    {
      out.add(path);
    }
  }

  static Result check(File bog)
  {
    Result result = new Result(bog.getAbsolutePath());
    ValueDocDecoder decoder = null;
    WarningCollector warnings = new WarningCollector();
    try
    {
      System.err.println("INFO [bogcheck] opening " + bog.getAbsolutePath());
      System.err.flush();
      decoder = new ValueDocDecoder(bog);
      System.err.println("INFO [bogcheck] decoder opened, warningCount=" + decoder.getWarningCount());
      System.err.flush();
      Logger log = Logger.getLogger("bogcheck." + bog.getName());
      log.setUseParentHandlers(false);
      log.setLevel(Level.ALL);
      log.addHandler(warnings);
      decoder.setLog(log);

      System.err.println("INFO [bogcheck] decodeDocument start");
      System.err.flush();
      BValue rootVal = decoder.decodeDocument();
      System.err.println("INFO [bogcheck] decodeDocument done type=" + (rootVal == null ? "null" : rootVal.getClass().getName()));
      System.err.flush();
      result.decodeWarnings = decoder.getWarningCount();
      result.capturedWarnings.addAll(warnings.messages);
      for (int wi = 0; wi < warnings.messages.size(); wi++)
      {
        String w = String.valueOf(warnings.messages.get(wi)).toLowerCase();
        if (w.indexOf("not found") >= 0 || w.indexOf("unknown type") >= 0)
        {
          result.errors.add("BAD_TYPE: " + warnings.messages.get(wi));
        }
      }

      if (rootVal == null)
      {
        result.errors.add("DECODE: decoder returned null document");
        return result;
      }

      result.rootType = typeName(rootVal);

      Map handleMap = new LinkedHashMap();
      List components = new ArrayList();
      if (rootVal instanceof BComplex)
      {
        walk((BComplex) rootVal, components, handleMap, result);
      }
      else
      {
        result.errors.add("DECODE: root is not a BComplex, type=" + result.rootType);
        return result;
      }

      result.componentCount = components.size();
      result.linkCount = 0;

      for (int i = 0; i < components.size(); i++)
      {
        BComponent comp = (BComponent) components.get(i);
        checkLinks(comp, handleMap, result);
      }
      checkTextNotes(components, result);
    }
    catch (Throwable t)
    {
      result.errors.add("DECODE: " + shortThrowable(t));
      result.capturedWarnings.addAll(warnings.messages);
    }
    finally
    {
      if (decoder != null)
      {
        try { decoder.close(); } catch (Throwable ignore) {}
      }
    }
    return result;
  }

  static void walk(BComplex node, List components, Map handleMap, Result result)
  {
    if (node instanceof BComponent)
    {
      BComponent comp = (BComponent) node;
      components.add(comp);
      Object handle = comp.getHandle();
      if (handle != null)
      {
        handleMap.put(String.valueOf(handle), comp);
        handleMap.put("h:" + handle, comp);
      }
      result.typeCounts.put(typeName(comp),
          Integer.valueOf(intValue(result.typeCounts.get(typeName(comp))) + 1));
    }

    Property[] props = node.getPropertiesArray();
    if (props == null)
    {
      return;
    }
    for (int i = 0; i < props.length; i++)
    {
      Property p = props[i];
      BValue val;
      try
      {
        val = node.get(p);
      }
      catch (Throwable t)
      {
        result.errors.add("SLOT: cannot read " + pathOf(node) + "." + p.getName() +
            " (" + shortThrowable(t) + ")");
        continue;
      }
      if (val instanceof BComplex && !(val instanceof BLink))
      {
        walk((BComplex) val, components, handleMap, result);
      }
    }
  }

  /**
   * Wire-sheet notes (baja:WsTextBlock): the text must be non-empty, the
   * wsAnnotation must carry x,y,width,height, and no sibling component's
   * anchor point may fall inside the note's rectangle.
   */
  static void checkTextNotes(List components, Result result)
  {
    for (int i = 0; i < components.size(); i++)
    {
      BComponent note = (BComponent) components.get(i);
      if (!typeName(note).endsWith("WsTextBlock")) continue;
      String where = pathOf(note);
      BValue text = note.get("text");
      String body = text == null ? "" : text.toString();
      if (body.trim().length() == 0) result.errors.add("NOTE: empty text on " + where);
      BValue ann = note.get("wsAnnotation");
      String[] parts = ann == null ? new String[0] : ann.toString().split(",");
      if (parts.length != 4)
      {
        result.errors.add("NOTE: wsAnnotation on " + where + " is '" + ann + "', expected x,y,width,height");
        continue;
      }
      int x, y, w, h;
      try
      {
        x = Integer.parseInt(parts[0].trim()); y = Integer.parseInt(parts[1].trim());
        w = Integer.parseInt(parts[2].trim()); h = Integer.parseInt(parts[3].trim());
      }
      catch (NumberFormatException e)
      {
        result.errors.add("NOTE: non-integer wsAnnotation on " + where + ": " + ann);
        continue;
      }
      BComplex parent = note.getParent();
      for (int j = 0; j < components.size(); j++)
      {
        BComponent other = (BComponent) components.get(j);
        if (other == note || other.getParent() != parent) continue;
        BValue oa = other.get("wsAnnotation");
        if (oa == null) continue;
        String[] op = oa.toString().split(",");
        if (op.length < 2) continue;
        try
        {
          int ox = Integer.parseInt(op[0].trim()), oy = Integer.parseInt(op[1].trim());
          if (ox >= x && ox <= x + w && oy >= y && oy <= y + h)
            result.errors.add("NOTE_OVERLAP: " + pathOf(other) + " at " + ox + "," + oy + " lies inside " + where);
        }
        catch (NumberFormatException ignore) {}
      }
      result.noteCount++;
    }
  }

  static void checkLinks(BComponent target, Map handleMap, Result result)
  {
    BLink[] links;
    try
    {
      links = target.getLinks();
    }
    catch (Throwable t)
    {
      result.errors.add("LINK: cannot list links on " + pathOf(target) +
          " (" + shortThrowable(t) + ")");
      return;
    }
    if (links == null)
    {
      return;
    }

    for (int i = 0; i < links.length; i++)
    {
      BLink link = links[i];
      result.linkCount++;
      String linkName = link.getName();
      String loc = pathOf(target) + (linkName != null ? ("." + linkName) : "");

      String sourceSlotName = safe(link.getSourceSlotName());
      String targetSlotName = safe(link.getTargetSlotName());
      BOrd sourceOrd = link.getSourceOrd();
      String sourceOrdText = sourceOrd == null ? "<null>" : sourceOrd.toString();

      BComponent source = resolveSource(sourceOrd, sourceOrdText, handleMap, target);

      if (source == null)
      {
        result.errors.add("UNRESOLVED_LINK: " + loc +
            " sourceOrd=" + sourceOrdText +
            " " + sourceSlotName + " -> " + targetSlotName);
        continue;
      }

      Slot sourceSlot = null;
      Slot targetSlot = null;
      try { sourceSlot = source.getSlot(sourceSlotName); } catch (Throwable t) { sourceSlot = null; }
      try { targetSlot = target.getSlot(targetSlotName); } catch (Throwable t) { targetSlot = null; }

      if (sourceSlotName.length() == 0 || sourceSlot == null)
      {
        result.errors.add("SLOT: " + loc +
            " missing source slot '" + sourceSlotName + "' on " +
            pathOf(source) + " (" + typeName(source) + ")");
      }
      if (targetSlotName.length() == 0 || targetSlot == null)
      {
        result.errors.add("SLOT: " + loc +
            " missing target slot '" + targetSlotName + "' on " +
            pathOf(target) + " (" + typeName(target) + ")");
      }

      if (sourceSlot != null && targetSlot != null)
      {
        try
        {
          LinkCheck check = target.checkLink(source, sourceSlot, targetSlot, null);
          if (check != null && !check.isValid())
          {
            String reason = check.getInvalidReason();
            // The link already exists in the decoded graph, so this
            // message means the link is present, not that it is invalid.
            if (reason != null && reason.toLowerCase().indexOf("duplicate link") >= 0)
            {
              // ok
            }
            else
            {
              result.errors.add("LINK_TYPE: " + loc + " " +
                  pathOf(source) + "." + sourceSlotName + " (" + typeName(source) + ") -> " +
                  pathOf(target) + "." + targetSlotName + " (" + typeName(target) + ")" +
                  " reason=" + reason);
            }
          }
        }
        catch (Throwable t)
        {
          result.errors.add("LINK_TYPE: " + loc + " checkLink failed: " + shortThrowable(t));
        }
      }
    }
  }

  static BComponent resolveSource(BOrd sourceOrd, String sourceOrdText, Map handleMap, BComponent target)
  {
    // Only use the handle map built from the decoded tree. Resolving
    // BOrd.get() on an unmounted graph can hang on a missing handle.
    if (sourceOrdText != null)
    {
      BComponent byHandle = (BComponent) handleMap.get(sourceOrdText);
      if (byHandle == null && sourceOrdText.startsWith("h:"))
      {
        byHandle = (BComponent) handleMap.get(sourceOrdText.substring(2));
      }
      if (byHandle != null)
      {
        return byHandle;
      }
    }
    return null;
  }

  static String pathOf(BComplex node)
  {
    if (node == null)
    {
      return "<null>";
    }
    try
    {
      if (node instanceof BComponent)
      {
        String p = ((BComponent) node).toPathString();
        if (p != null && p.length() > 0)
        {
          return p;
        }
      }
    }
    catch (Throwable ignore)
    {
    }
    try
    {
      String name = node.getName();
      BComplex parent = node.getParent();
      if (parent == null)
      {
        return name != null && name.length() > 0 ? name : typeName(node);
      }
      return pathOf(parent) + "/" + (name != null ? name : "?");
    }
    catch (Throwable t)
    {
      return typeName(node);
    }
  }

  static String typeName(BValue v)
  {
    if (v == null)
    {
      return "<null>";
    }
    try
    {
      Type t = v.getType();
      return t != null ? t.toString() : v.getClass().getName();
    }
    catch (Throwable t)
    {
      return v.getClass().getName();
    }
  }

  static String safe(String s)
  {
    return s == null ? "" : s;
  }

  static int intValue(Object o)
  {
    return o instanceof Integer ? ((Integer) o).intValue() : 0;
  }

  static String shortThrowable(Throwable t)
  {
    StringBuilder sb = new StringBuilder();
    Throwable cur = t;
    int depth = 0;
    while (cur != null && depth < 4)
    {
      if (depth > 0)
      {
        sb.append(" caused by ");
      }
      sb.append(cur.getClass().getName());
      if (cur.getMessage() != null)
      {
        sb.append(": ").append(cur.getMessage());
      }
      cur = cur.getCause();
      depth++;
    }
    return sb.toString();
  }

  /** SHA-256 of the archive bytes, so a verdict binds to one exact file. */
  static String sha256(File f)
  {
    java.io.InputStream in = null;
    try
    {
      java.security.MessageDigest md = java.security.MessageDigest.getInstance("SHA-256");
      in = new java.io.FileInputStream(f);
      byte[] buf = new byte[8192];
      int n;
      while ((n = in.read(buf)) > 0)
      {
        md.update(buf, 0, n);
      }
      byte[] d = md.digest();
      StringBuffer sb = new StringBuffer();
      for (int i = 0; i < d.length; i++)
      {
        sb.append(Integer.toHexString((d[i] & 0xff) | 0x100).substring(1));
      }
      return sb.toString();
    }
    catch (Throwable t)
    {
      return "unavailable";
    }
    finally
    {
      if (in != null)
      {
        try { in.close(); } catch (Throwable ignore) { }
      }
    }
  }

  /** Version of the installed baja module (reflection keeps this optional). */
  static String bajaVersion()
  {
    try
    {
      Class sys = Class.forName("javax.baja.sys.Sys");
      Object module = sys.getMethod("loadModule", new Class[] { String.class })
          .invoke(null, new Object[] { "baja" });
      Object version = module.getClass().getMethod("getVendorVersion", new Class[0])
          .invoke(module, new Object[0]);
      return String.valueOf(version);
    }
    catch (Throwable t)
    {
      // fall through to the jar manifest
    }
    try
    {
      Package pkg = Class.forName("javax.baja.sys.Sys").getPackage();
      String v = pkg == null ? null : pkg.getImplementationVersion();
      return v == null ? "unknown" : v;
    }
    catch (Throwable t)
    {
      return "unknown";
    }
  }

  static void printResult(PrintStream out, Result r)
  {
    out.println("============================================================");
    out.println((r.ok() ? "PASS" : "FAIL") + "  " + r.path);
    out.println("  sha256=" + sha256(new File(r.path)));
    out.println("  rootType=" + r.rootType +
        "  components=" + r.componentCount +
        "  links=" + r.linkCount +
        "  notes=" + r.noteCount +
        "  decoderWarnings=" + r.decodeWarnings);
    if (!r.typeCounts.isEmpty())
    {
      out.println("  types:");
      Object[] keys = r.typeCounts.keySet().toArray();
      java.util.Arrays.sort(keys);
      for (int i = 0; i < keys.length; i++)
      {
        out.println("    " + keys[i] + "  " + r.typeCounts.get(keys[i]));
      }
    }
    for (int i = 0; i < r.capturedWarnings.size(); i++)
    {
      out.println("  WARN  " + r.capturedWarnings.get(i));
    }
    for (int i = 0; i < r.errors.size(); i++)
    {
      out.println("  ERROR " + r.errors.get(i));
    }
  }

  static final class Result
  {
    final String path;
    String rootType = "<undecoded>";
    int componentCount;
    int linkCount;
    int noteCount;
    int decodeWarnings;
    final List errors = new ArrayList();
    final List capturedWarnings = new ArrayList();
    final Map typeCounts = new LinkedHashMap();

    Result(String path)
    {
      this.path = path;
    }

    boolean ok()
    {
      return errors.isEmpty();
    }
  }

  static final class WarningCollector extends Handler
  {
    final List messages = new ArrayList();

    public void publish(LogRecord record)
    {
      if (record == null)
      {
        return;
      }
      String msg = record.getLevel() + ": " + record.getMessage();
      if (record.getThrown() != null)
      {
        msg += " (" + shortThrowable(record.getThrown()) + ")";
      }
      messages.add(msg);
    }

    public void flush() {}
    public void close() {}
  }
}

