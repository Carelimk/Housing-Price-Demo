package com.housingprice.market.ml;

import com.fasterxml.jackson.databind.JsonNode;
import com.housingprice.market.dto.HouseFeatures;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;

import java.net.SocketTimeoutException;
import java.net.http.HttpTimeoutException;
import java.util.List;
import java.util.Map;

@Component
public class MlClient {

    private final RestClient client;

    public MlClient(RestClient mlRestClient) {
        this.client = mlRestClient;
    }

    public PredictionResult predict(HouseFeatures house) {
        try {
            PredictResponse response = client.post()
                    .uri("/api/v1/predict")
                    .body(Map.of("houses", List.of(house)))
                    .retrieve()
                    .body(PredictResponse.class);
            if (response == null || response.predictions() == null || response.predictions().isEmpty()) {
                throw new MlUnavailableException("Prediction service returned no prediction");
            }
            PredictResponse.Prediction prediction = response.predictions().getFirst();
            return new PredictionResult(
                    prediction.predictedPrice(),
                    prediction.warnings() == null ? List.of() : prediction.warnings(),
                    response.modelVersion()
            );
        } catch (RestClientResponseException exception) {
            if (exception.getStatusCode().value() == HttpStatus.UNPROCESSABLE_ENTITY.value()) {
                throw new MlValidationException(exception.getResponseBodyAsString());
            }
            throw new MlUnavailableException("Prediction service is unavailable", exception);
        } catch (ResourceAccessException exception) {
            if (isTimeout(exception)) {
                throw new MlTimeoutException("Prediction service timed out", exception);
            }
            throw new MlUnavailableException("Prediction service is unavailable", exception);
        }
    }

    public JsonNode modelInfo() {
        try {
            JsonNode response = client.get()
                    .uri("/api/v1/model-info")
                    .retrieve()
                    .body(JsonNode.class);
            if (response == null) {
                throw new MlUnavailableException("Model info response is empty");
            }
            return response;
        } catch (RestClientResponseException exception) {
            throw new MlUnavailableException("Model info is unavailable", exception);
        } catch (ResourceAccessException exception) {
            throw new MlUnavailableException("Model info is unavailable", exception);
        }
    }

    public boolean health() {
        try {
            client.get().uri("/health").retrieve().toBodilessEntity();
            return true;
        } catch (RuntimeException exception) {
            return false;
        }
    }

    private static boolean isTimeout(Throwable throwable) {
        Throwable current = throwable;
        while (current != null) {
            if (current instanceof SocketTimeoutException || current instanceof HttpTimeoutException) {
                return true;
            }
            current = current.getCause();
        }
        return false;
    }
}
