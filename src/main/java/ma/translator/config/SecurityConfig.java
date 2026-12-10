
package ma.translator.config;

import java.util.List;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.core.userdetails.UserDetails;
import org.springframework.security.core.userdetails.UserDetailsService;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;

/**
 * Configures HTTP security for the application, including Basic
 * Authentication, CORS rules, and the development user account.
 * The in-memory credentials are for development only.
 */

/**
 * Configures HTTP security using Spring Security.
 * HTTP Basic authentication is required for all requests except OPTIONS
 * preflight requests. This is not an implementation of Jakarta Authentication.
 * The in-memory account is intended for development only.
 */
@Configuration
public class SecurityConfig {

    // Configuration de la sécurité
    /**
     * Enables HTTP Basic authentication and requires authentication for every
     * request except CORS preflight OPTIONS requests.
     *
     * security rules
     */
    @Bean
    public SecurityFilterChain securityFilterChain(HttpSecurity http)
            throws Exception {

        http
                .cors(Customizer.withDefaults())
                .csrf(csrf -> csrf.disable())
                .authorizeHttpRequests(auth -> auth
                        .requestMatchers(HttpMethod.OPTIONS, "/**").permitAll()
                        .anyRequest().authenticated()
                )
                .httpBasic(Customizer.withDefaults());

        return http.build();
    }

    // Configuration CORS
    // CORS setup for clients
    @Bean
    public CorsConfigurationSource corsConfigurationSource() {

        CorsConfiguration config = new CorsConfiguration();

        config.setAllowedOrigins(List.of(
                // React Native Web
                "http://localhost:8081",
                "http://localhost:8082",
                "http://127.0.0.1:8081",
                "http://127.0.0.1:8082",

                // Extension Chrome
                "chrome-extension://jeegnkgmiijjcdhgnglefceflfmhmldm"
        ));

        config.setAllowedMethods(List.of(
                "GET",
                "POST",
                "OPTIONS"
        ));

        config.setAllowedHeaders(List.of(
                "Authorization",
                "Content-Type"
        ));

        config.setAllowCredentials(true);

        UrlBasedCorsConfigurationSource source =
                new UrlBasedCorsConfigurationSource();

        source.registerCorsConfiguration("/**", config);

        return source;
    }

    // Utilisateur pour Basic Authentication
    /**
     * Defines the in-memory development user used for HTTP Basic authentication.
     * The password is encoded with the configured PasswordEncoder.
     */
    @Bean
    public UserDetailsService userDetailsService(PasswordEncoder encoder) {

        UserDetails user = User.builder()
                .username("admin")
                .password(encoder.encode("admin123"))
                .roles("USER")
                .build();

        return new InMemoryUserDetailsManager(user);
    }

    // Encodage du mot de passe
    /**
     * Provides BCrypt password encoding for Spring Security authentication.
     */
    @Bean
    public PasswordEncoder passwordEncoder() {
        return new BCryptPasswordEncoder();
    }
}
