import java.io.File;
import java.lang.instrument.Instrumentation;
import java.util.concurrent.Executor;

public class Blur {
    public static void premain(String file, Instrumentation game) {
        Thread watcher = new Thread(() -> {
            try {
                while (!new File(file).exists()) Thread.sleep(100);
                for (Class<?> one : game.getAllLoadedClasses()) {
                    if (!one.getName().equals("net.minecraft.client.Minecraft")) continue;
                    Object client = one.getMethod("getInstance").invoke(null);
                    Object mouse = one.getField("mouseHandler").get(client);
                    ((Executor) client).execute(() -> {
                        try {
                            mouse.getClass().getMethod("releaseMouse").invoke(mouse);
                            System.out.println("the game lost the mouse");
                        } catch (ReflectiveOperationException why) {
                            throw new RuntimeException(why);
                        }
                    });
                }
            } catch (ReflectiveOperationException | InterruptedException why) {
                throw new RuntimeException(why);
            }
        });
        watcher.setDaemon(true);
        watcher.start();
    }
}
