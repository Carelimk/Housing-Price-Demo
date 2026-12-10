package com.housingprice.market.service;

import com.housingprice.market.dto.PropertyRow;
import com.housingprice.market.filter.Direction;
import com.housingprice.market.filter.MarketFilter;
import com.housingprice.market.filter.SortField;
import com.housingprice.market.repository.MarketRepository;
import org.junit.jupiter.api.Test;

import java.io.ByteArrayOutputStream;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class ExportServiceTest {

    private final MarketRepository repository = mock(MarketRepository.class);
    private final ExportService service = new ExportService(repository, 100);

    private final MarketFilter filter = new MarketFilter(
            null, null, List.of(), null, null, null, null, null, null
    );

    private final PropertyRow row = new PropertyRow(
            1, 1550, new BigDecimal("3.0"), new BigDecimal("2.0"), 1997,
            new BigDecimal("6800"), new BigDecimal("4.1"), new BigDecimal("7.6"),
            new BigDecimal("185000"), new BigDecimal("119.35")
    );

    @Test
    void writesCsvWithHeaderAndRow() throws Exception {
        when(repository.exportRows(any(), any(), any(), anyInt())).thenReturn(List.of(row));
        ByteArrayOutputStream output = new ByteArrayOutputStream();

        service.writeCsv(filter, SortField.PRICE, Direction.DESC, output);

        String csv = output.toString(StandardCharsets.UTF_8);
        assertThat(csv).contains("square_footage");
        assertThat(csv).contains("1550");
        assertThat(csv).contains("185000");
    }

    @Test
    void writesPdfWithPdfHeader() {
        when(repository.exportRows(any(), any(), any(), anyInt())).thenReturn(List.of(row));
        ByteArrayOutputStream output = new ByteArrayOutputStream();

        service.writePdf(filter, SortField.PRICE, Direction.DESC, output);

        assertThat(output.toByteArray()).startsWith("%PDF".getBytes(StandardCharsets.US_ASCII));
    }
}
