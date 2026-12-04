package service;

import model.Label;
import model.Task;
import model.TaskStatusFilter;

import javafx.collections.FXCollections;
import javafx.collections.ObservableList;
import javafx.collections.transformation.FilteredList;

import java.util.UUID;
import java.util.function.Predicate;


public final class TaskService {
    private final ObservableList<Task> tasks = FXCollections.observableArrayList();

    private final FilteredList<Task> filteredTasks = new FilteredList<>(tasks, task -> true);
    private String keyword = "";
    private TaskStatusFilter statusFilter = TaskStatusFilter.ALL;

    public ObservableList<Task> getTasks() {
        return tasks;
    }

    // &begin[FindTasks]
    public ObservableList<Task> getFilteredTasks() {
        return filteredTasks;
    }
    // &end[FindTasks]

    // &begin[KeywordSearch]
    public void setKeywordFilter(String keyword) {
        this.keyword = keyword == null ? "" : keyword.trim().toLowerCase();
        refreshFilter();
    }
    // &end[KeywordSearch]

    // &begin[StatusFilter]
    public void setStatusFilter(TaskStatusFilter statusFilter) {
        this.statusFilter = statusFilter == null ? TaskStatusFilter.ALL : statusFilter;
        refreshFilter();
    }
    // &end[StatusFilter]

    // &begin[FindTasks]
    private void refreshFilter() {
        String needle = keyword; // &line[KeywordSearch]
        Predicate<Task> byKeyword = task -> needle.isEmpty() || task.getTitle().toLowerCase().contains(needle); // &line[KeywordSearch]
        Predicate<Task> byStatus = statusFilter::matches; // &line[StatusFilter]
        filteredTasks.setPredicate(byKeyword.and(byStatus));
    }
    // &end[FindTasks]

    // &begin[CompleteTasks]
    public void setCompleted(Task task, boolean completed) {
        task.setCompleted(completed);
        refreshFilter();
    }
    // &end[CompleteTasks]

    // &begin[CreateTasks]
    public Task createTask(String title) {
        Task task = new Task(UUID.randomUUID().toString(), title.trim());
        tasks.add(task);
        return task;
    }
    // &end[CreateTasks]

    public void restore(Task task) {
        tasks.add(task);
    }

    // &begin[AssignTaskLabels]
    public void assignLabel(Task task, Label label) {
        task.setLabelId(label == null ? null : label.id());
    }
    // &end[AssignTaskLabels]

    public void removeLabel(Task task) {
        task.setLabelId(null);
    }
}
