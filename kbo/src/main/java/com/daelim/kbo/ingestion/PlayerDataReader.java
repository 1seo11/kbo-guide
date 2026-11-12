package com.daelim.kbo.ingestion;
import com.daelim.kbo.player.PlayerData;
import java.io.IOException;
import java.nio.file.Path;
import java.util.List;
public interface PlayerDataReader {
    List<PlayerData> read(Path path, int season) throws IOException;
}
