package com.housingprice.market.service;

import com.housingprice.market.dto.PropertyRow;
import com.housingprice.market.filter.Direction;
import com.housingprice.market.filter.MarketFilter;
import com.housingprice.market.filter.SortField;
import com.housingprice.market.repository.MarketRepository;
import com.lowagie.text.Document;
import com.lowagie.text.DocumentException;
import com.lowagie.text.Font;
import com.lowagie.text.FontFactory;
import com.lowagie.text.PageSize;
import com.lowagie.text.Paragraph;
import com.lowagie.text.Phrase;
import com.lowagie.text.pdf.PdfPCell;
import com.lowagie.text.pdf.PdfPTable;
import com.lowagie.text.pdf.PdfWriter;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.io.OutputStream;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.util.List;

@Service
public class ExportService {

    private final MarketRepository repository;
    private final int maxRows;

    public ExportService(
            MarketRepository repository,
            @Value("${market.export-max-rows:5000}") int maxRows
    ) {
        this.repository = repository;
        this.maxRows = maxRows;
    }

    public void writeCsv(
            MarketFilter filter,
            SortField sort,
            Direction direction,
            OutputStream output
    ) throws IOException {
        List<PropertyRow> rows = repository.exportRows(filter, sort, direction, maxRows);
        try (CSVPrinter printer = new CSVPrinter(
                new OutputStreamWriter(output, StandardCharsets.UTF_8),
                CSVFormat.DEFAULT.builder()
                        .setHeader(
                                "id", "square_footage", "bedrooms", "bathrooms", "year_built",
                                "lot_size", "distance_to_city_center", "school_rating",
                                "price", "price_per_sqft"
                        )
                        .build()
        )) {
            for (PropertyRow row : rows) {
                printer.printRecord(
                        row.id(),
                        row.squareFootage(),
                        row.bedrooms(),
                        row.bathrooms(),
                        row.yearBuilt(),
                        row.lotSize(),
                        row.distanceToCityCenter(),
                        row.schoolRating(),
                        row.price(),
                        row.pricePerSqft()
                );
            }
        }
    }

    public void writePdf(
            MarketFilter filter,
            SortField sort,
            Direction direction,
            OutputStream output
    ) {
        List<PropertyRow> rows = repository.exportRows(filter, sort, direction, maxRows);
        Document document = new Document(PageSize.A4.rotate(), 24, 24, 24, 24);
        try {
            PdfWriter.getInstance(document, output);
            document.open();
            Font titleFont = FontFactory.getFont(FontFactory.HELVETICA_BOLD, 14);
            Font bodyFont = FontFactory.getFont(FontFactory.HELVETICA, 8);
            document.add(new Paragraph("Property Market Analysis", titleFont));
            document.add(new Paragraph(
                    "Filtered export · " + rows.size() + " properties · sorted by "
                            + sort.name().toLowerCase() + " " + direction.name().toLowerCase(),
                    bodyFont
            ));
            document.add(new Paragraph(" "));

            PdfPTable table = new PdfPTable(10);
            table.setWidthPercentage(100);
            table.setWidths(new float[]{1.1f, 1.4f, 1.1f, 1.1f, 1.1f, 1.3f, 1.8f, 1.3f, 1.4f, 1.5f});
            String[] headers = {
                    "ID", "Sq ft", "Beds", "Baths", "Year", "Lot", "Distance", "School",
                    "Price", "Price/sqft"
            };
            for (String header : headers) {
                PdfPCell cell = new PdfPCell(new Phrase(header, FontFactory.getFont(
                        FontFactory.HELVETICA_BOLD, 8)));
                table.addCell(cell);
            }
            for (PropertyRow row : rows) {
                table.addCell(new Phrase(String.valueOf(row.id()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.squareFootage()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.bedrooms()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.bathrooms()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.yearBuilt()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.lotSize()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.distanceToCityCenter()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.schoolRating()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.price()), bodyFont));
                table.addCell(new Phrase(String.valueOf(row.pricePerSqft()), bodyFont));
            }
            document.add(table);
        } catch (DocumentException exception) {
            throw new IllegalStateException("Could not generate PDF export", exception);
        } finally {
            document.close();
        }
    }
}
