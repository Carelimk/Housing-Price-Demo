package com.housingprice.market.api;

import com.housingprice.market.filter.Direction;
import com.housingprice.market.filter.FilterParams;
import com.housingprice.market.filter.SortField;
import com.housingprice.market.service.ExportService;
import jakarta.servlet.http.HttpServletResponse;
import org.springdoc.core.annotations.ParameterObject;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.io.IOException;

@RestController
@RequestMapping("/api/v1/market")
public class ExportController {

    private final ExportService exportService;

    public ExportController(ExportService exportService) {
        this.exportService = exportService;
    }

    @GetMapping("/export.csv")
    public void csv(
            @RequestParam(defaultValue = "price") String sort,
            @RequestParam(defaultValue = "desc") String direction,
            @ParameterObject @ModelAttribute FilterParams params,
            HttpServletResponse response
    ) throws IOException {
        var filter = params.toFilter();
        filter.validate();
        response.setContentType("text/csv;charset=UTF-8");
        response.setHeader("Content-Disposition", "attachment; filename=market-properties.csv");
        exportService.writeCsv(filter, SortField.from(sort), Direction.from(direction), response.getOutputStream());
    }

    @GetMapping("/export.pdf")
    public void pdf(
            @RequestParam(defaultValue = "price") String sort,
            @RequestParam(defaultValue = "desc") String direction,
            @ParameterObject @ModelAttribute FilterParams params,
            HttpServletResponse response
    ) {
        var filter = params.toFilter();
        filter.validate();
        response.setContentType("application/pdf");
        response.setHeader("Content-Disposition", "attachment; filename=market-properties.pdf");
        try {
            exportService.writePdf(
                    filter,
                    SortField.from(sort),
                    Direction.from(direction),
                    response.getOutputStream()
            );
        } catch (IOException exception) {
            throw new IllegalStateException("Could not write PDF response", exception);
        }
    }
}
