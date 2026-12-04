import java.nio.file.Path;
import javafx.application.Application;
import javafx.scene.Scene;
import javafx.stage.Stage;

public class TaskManagerApplication extends Application {

    @Override
    public void start(Stage stage) {
        LabelService labelService = new LabelService();
        JsonTaskPersistence persistence = new JsonTaskPersistence(
                Path.of(System.getProperty("user.home"), ".taskmanager", "data.json")); // &line[TaskPersistence,LabelPersistence]
        TaskService taskService = new TaskService(labelService, persistence);
        MainController controller = new MainController(taskService, labelService);

        Scene scene = new Scene(controller.getView(), 800, 600);
        scene.getStylesheets().add(getClass().getResource("/taskmanager/styles.css").toExternalForm());

        stage.setTitle("Task Manager");
        stage.setScene(scene);
        stage.show();
    }

    public static void main(String[] args) {
        launch(args);
    }
}
