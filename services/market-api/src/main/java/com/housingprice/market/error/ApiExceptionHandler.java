package com.housingprice.market.error;

import com.housingprice.market.ml.MlTimeoutException;
import com.housingprice.market.ml.MlUnavailableException;
import com.housingprice.market.ml.MlValidationException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.ResponseEntity;
import org.springframework.validation.BindException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingServletRequestParameterException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.method.annotation.HandlerMethodValidationException;

import java.net.URI;
import java.util.LinkedHashMap;
import java.util.Map;

@RestControllerAdvice
public class ApiExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(ApiExceptionHandler.class);

    @ExceptionHandler({BadRequestException.class, IllegalArgumentException.class})
    public ResponseEntity<ProblemDetail> badRequest(RuntimeException exception) {
        return problem(HttpStatus.BAD_REQUEST, exception.getMessage());
    }

    @ExceptionHandler(NotFoundException.class)
    public ResponseEntity<ProblemDetail> notFound(NotFoundException exception) {
        return problem(HttpStatus.NOT_FOUND, exception.getMessage());
    }

    @ExceptionHandler(MlValidationException.class)
    public ResponseEntity<ProblemDetail> mlValidation(MlValidationException exception) {
        return problem(HttpStatus.UNPROCESSABLE_ENTITY, "Prediction service rejected the input");
    }

    @ExceptionHandler(MlUnavailableException.class)
    public ResponseEntity<ProblemDetail> mlUnavailable(MlUnavailableException exception) {
        return problem(HttpStatus.SERVICE_UNAVAILABLE, "Prediction service is unavailable");
    }

    @ExceptionHandler(MlTimeoutException.class)
    public ResponseEntity<ProblemDetail> mlTimeout(MlTimeoutException exception) {
        return problem(HttpStatus.GATEWAY_TIMEOUT, "Prediction service timed out");
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ProblemDetail> validation(MethodArgumentNotValidException exception) {
        Map<String, String> errors = new LinkedHashMap<>();
        exception.getBindingResult().getFieldErrors().forEach(error ->
                errors.put(error.getField(), error.getDefaultMessage()));
        ProblemDetail detail = ProblemDetail.forStatusAndDetail(
                HttpStatus.BAD_REQUEST, "Request validation failed");
        detail.setProperty("errors", errors);
        return respond(HttpStatus.BAD_REQUEST, detail);
    }

    @ExceptionHandler(BindException.class)
    public ResponseEntity<ProblemDetail> binding(BindException exception) {
        Map<String, String> errors = new LinkedHashMap<>();
        exception.getBindingResult().getFieldErrors().forEach(error ->
                errors.put(error.getField(), error.getDefaultMessage()));
        ProblemDetail detail = ProblemDetail.forStatusAndDetail(
                HttpStatus.BAD_REQUEST, "Request validation failed");
        detail.setProperty("errors", errors);
        return respond(HttpStatus.BAD_REQUEST, detail);
    }

    @ExceptionHandler({
            MethodArgumentTypeMismatchException.class,
            MissingServletRequestParameterException.class,
            HttpMessageNotReadableException.class,
            HandlerMethodValidationException.class
    })
    public ResponseEntity<ProblemDetail> badRequest(Exception exception) {
        return problem(HttpStatus.BAD_REQUEST, "Malformed request: " + exception.getMessage());
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ProblemDetail> unexpected(Exception exception) {
        log.error("Unhandled market API error", exception);
        return problem(HttpStatus.INTERNAL_SERVER_ERROR, "Internal server error");
    }

    private ResponseEntity<ProblemDetail> problem(HttpStatus status, String message) {
        return respond(status, ProblemDetail.forStatusAndDetail(status, message));
    }

    private ResponseEntity<ProblemDetail> respond(HttpStatus status, ProblemDetail detail) {
        detail.setType(URI.create("about:blank"));
        return ResponseEntity.status(status).body(detail);
    }
}
