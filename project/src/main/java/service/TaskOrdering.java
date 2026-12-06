package service;

import model.Task;

import java.time.LocalDate;
import java.util.Comparator;

public final class TaskOrdering {
    private TaskOrdering() {
    }

    public static Comparator<Task> defaultComparator() {
        Comparator<Task> ordering = Comparator.comparing(Task::isCompleted)
                .thenComparing(Task::getPriority, Comparator.reverseOrder());
        ordering = ordering.thenComparing(task -> !task.isOverdue(LocalDate.now())); // &line[OverdueTasks]
        ordering = ordering.thenComparing(Task::getDueDate,
                Comparator.nullsLast(Comparator.naturalOrder())); // &line[TaskDueDates]
        return ordering;
    }
}
