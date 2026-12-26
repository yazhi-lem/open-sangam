package dev.yazhi.avai.app.data

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.Index
import androidx.room.Insert
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase
import androidx.room.Update
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import kotlinx.coroutines.flow.Flow

/** A debate room. [seated] is a comma-separated list of pulavar ids. */
@Entity(tableName = "courtyard_rooms")
data class CourtyardRoomEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val title: String,
    val hall: String,
    val seated: String,
    val artifactId: String?,
    val lastActive: Long,
)

/** One message in a room. [speaker] is "user" or a pulavar id; [citations] comma-separated ids. */
@Entity(
    tableName = "courtyard_messages",
    foreignKeys = [ForeignKey(
        entity = CourtyardRoomEntity::class,
        parentColumns = ["id"],
        childColumns = ["roomId"],
        onDelete = ForeignKey.CASCADE,
    )],
    indices = [Index("roomId")],
)
data class CourtyardMessageEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val roomId: Long,
    val speaker: String,
    val text: String,
    val citations: String,
    val createdAt: Long,
)

@Entity(tableName = "saved_poems")
data class SavedPoemEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val title: String,
    val thinai: String?,
    val form: String,
    val lines: String,
    val porul: String,
    /** The yaappu summary and critique cards, JSON. */
    val critiqueJson: String?,
    val createdAt: Long,
)

@Entity(tableName = "artifact_reflections", indices = [Index("artifactId"), Index("date")])
data class ArtifactReflectionEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val artifactId: String,
    val note: String,
    val bookmarked: Boolean,
    /** ISO date (yyyy-MM-dd) the artifact was the day's. */
    val date: String,
    val createdAt: Long,
)

/**
 * A report of model output the reader flagged, waiting to be delivered.
 * [json] is a core ContentReport. The row is deleted once the report is sent.
 */
@Entity(tableName = "content_reports")
data class ContentReportEntity(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val json: String,
    val createdAt: Long,
)

@Dao
interface ReportDao {
    @Insert
    suspend fun insert(r: ContentReportEntity): Long

    @Query("SELECT * FROM content_reports ORDER BY createdAt, id LIMIT :limit")
    suspend fun pending(limit: Int): List<ContentReportEntity>

    /** Keeps the newest [keep] rows. */
    @Query("DELETE FROM content_reports WHERE id NOT IN (SELECT id FROM content_reports ORDER BY createdAt DESC, id DESC LIMIT :keep)")
    suspend fun trimTo(keep: Int)

    @Query("DELETE FROM content_reports WHERE id = :id")
    suspend fun delete(id: Long)
}

@Dao
interface RoomDao {
    @Query("SELECT * FROM courtyard_rooms ORDER BY lastActive DESC")
    fun rooms(): Flow<List<CourtyardRoomEntity>>

    @Query("SELECT * FROM courtyard_rooms WHERE id = :id")
    fun room(id: Long): Flow<CourtyardRoomEntity?>

    @Insert
    suspend fun insert(room: CourtyardRoomEntity): Long

    @Query("UPDATE courtyard_rooms SET lastActive = :at WHERE id = :id")
    suspend fun touch(id: Long, at: Long)

    @Query("DELETE FROM courtyard_rooms WHERE id = :id")
    suspend fun delete(id: Long)

    @Query("SELECT * FROM courtyard_messages WHERE roomId = :roomId ORDER BY createdAt, id")
    fun messages(roomId: Long): Flow<List<CourtyardMessageEntity>>

    @Query("SELECT * FROM courtyard_messages WHERE roomId = :roomId ORDER BY createdAt, id")
    suspend fun messagesNow(roomId: Long): List<CourtyardMessageEntity>

    @Insert
    suspend fun insert(message: CourtyardMessageEntity): Long
}

@Dao
interface PoemDao {
    @Query("SELECT * FROM saved_poems ORDER BY createdAt DESC")
    fun poems(): Flow<List<SavedPoemEntity>>

    @Insert
    suspend fun insert(poem: SavedPoemEntity): Long

    @Query("DELETE FROM saved_poems WHERE id = :id")
    suspend fun delete(id: Long)
}

@Dao
interface ReflectionDao {
    @Query("SELECT * FROM artifact_reflections ORDER BY createdAt DESC")
    fun reflections(): Flow<List<ArtifactReflectionEntity>>

    @Query("SELECT * FROM artifact_reflections WHERE artifactId = :artifactId AND date = :date LIMIT 1")
    fun forDay(artifactId: String, date: String): Flow<ArtifactReflectionEntity?>

    @Query("SELECT * FROM artifact_reflections WHERE artifactId = :artifactId AND date = :date LIMIT 1")
    suspend fun forDayNow(artifactId: String, date: String): ArtifactReflectionEntity?

    @Insert
    suspend fun insert(r: ArtifactReflectionEntity): Long

    @Update
    suspend fun update(r: ArtifactReflectionEntity)

    @Query("DELETE FROM artifact_reflections WHERE id = :id")
    suspend fun delete(id: Long)
}

@Database(
    entities = [
        CourtyardRoomEntity::class, CourtyardMessageEntity::class,
        SavedPoemEntity::class, ArtifactReflectionEntity::class,
        ContentReportEntity::class,
    ],
    version = 2,
    exportSchema = true,
)
abstract class AvaiDatabase : RoomDatabase() {
    abstract fun rooms(): RoomDao
    abstract fun poems(): PoemDao
    abstract fun reflections(): ReflectionDao
    abstract fun reports(): ReportDao
}

/** v2 adds the report outbox; nothing else changes, so saved poems and debates are kept. */
val MIGRATION_1_2 = object : Migration(1, 2) {
    override fun migrate(db: SupportSQLiteDatabase) {
        db.execSQL(
            "CREATE TABLE IF NOT EXISTS `content_reports` (" +
                "`id` INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, `json` TEXT NOT NULL, `createdAt` INTEGER NOT NULL)"
        )
    }
}
