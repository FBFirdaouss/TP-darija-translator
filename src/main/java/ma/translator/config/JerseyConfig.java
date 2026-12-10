package ma.translator.config;

import org.glassfish.jersey.server.ResourceConfig;
import org.springframework.stereotype.Component;

/**
 * Configures Jersey to discover and register REST resources in
 * {@code ma.translator.resource}.
 */
@Component
public class JerseyConfig extends ResourceConfig {
    public JerseyConfig() {
        packages("ma.translator.resource");
    }
}
