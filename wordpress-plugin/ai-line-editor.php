<?php
/**
 * Plugin Name: AI LINE Website Editor - WordPress Connector
 * Plugin URI: https://github.com/your-repo/ai-line-editor
 * Description: WordPress plugin for AI LINE Website Editor - enables API access for content management
 * Version: 1.0.0
 * Author: Your Name
 * Author URI: https://yourwebsite.com
 * License: MIT
 * Text Domain: ai-line-editor
 * Domain Path: /languages
 */

// Prevent direct access
if (!defined('ABSPATH')) {
    exit;
}

// Plugin constants
define('AI_LINE_EDITOR_VERSION', '1.0.0');
define('AI_LINE_EDITOR_PATH', plugin_dir_path(__FILE__));
define('AI_LINE_EDITOR_URL', plugin_dir_url(__FILE__));
define('AI_LINE_EDITOR_BASENAME', plugin_basename(__FILE__));

/**
 * Main plugin class
 */
class AI_Line_Editor_WP {
    
    private static $instance = null;
    
    public static function get_instance() {
        if (null === self::$instance) {
            self::$instance = new self();
        }
        return self::$instance;
    }
    
    private function __construct() {
        add_action('init', array($this, 'load_textdomain'));
        add_action('rest_api_init', array($this, 'register_routes'));
    }
    
    public function load_textdomain() {
        load_plugin_textdomain(
            'ai-line-editor',
            false,
            dirname(AI_LINE_EDITOR_BASENAME) . '/languages'
        );
    }
    
    public function register_routes() {
        $namespace = 'ai-line-editor/v1';
        
        register_rest_route($namespace, '/verify', array(
            'methods' => 'GET',
            'callback' => array($this, 'verify_connection'),
            'permission_callback' => '__return_true',
        ));
        
        register_rest_route($namespace, '/content/search', array(
            'methods' => 'GET',
            'callback' => array($this, 'search_content'),
            'permission_callback' => '__return_true',
        ));
        
        register_rest_route($namespace, '/snapshots', array(
            'methods' => 'GET',
            'callback' => array($this, 'get_snapshots'),
            'permission_callback' => '__return_true',
        ));
        
        register_rest_route($namespace, '/snapshots', array(
            'methods' => 'POST',
            'callback' => array($this, 'create_snapshot'),
            'permission_callback' => '__return_true',
        ));
    }
    
    public function verify_connection($request) {
        $user = wp_get_current_user();
        
        return array(
            'success' => true,
            'message' => 'Connection verified',
            'user' => $user->ID ? $user->display_name : 'Anonymous',
            'site_url' => get_bloginfo('url'),
            'wp_version' => get_bloginfo('version'),
            'plugin_version' => AI_LINE_EDITOR_VERSION,
        );
    }
    
    public function search_content($request) {
        $query = sanitize_text_field($request->get_param('q'));
        $type = sanitize_text_field($request->get_param('type'));
        
        $args = array(
            's' => $query,
            'post_status' => 'any',
            'posts_per_page' => 20,
        );
        
        if ($type && $type !== 'all') {
            $args['post_type'] = $type;
        }
        
        $posts = get_posts($args);
        
        $results = array();
        foreach ($posts as $post) {
            $results[] = array(
                'id' => $post->ID,
                'title' => $post->post_title,
                'type' => $post->post_type,
                'status' => $post->post_status,
            );
        }
        
        return array(
            'query' => $query,
            'total' => count($results),
            'results' => $results,
        );
    }
    
    public function get_snapshots($request) {
        $snapshots = get_option('ai_line_editor_snapshots', array());
        return array_values($snapshots);
    }
    
    public function create_snapshot($request) {
        $content_type = sanitize_text_field($request->get_param('content_type'));
        $content_id = sanitize_text_field($request->get_param('content_id'));
        
        $post = get_post($content_id);
        
        if (!$post) {
            return new WP_Error('not_found', 'Content not found', array('status' => 404));
        }
        
        $snapshot = array(
            'id' => uniqid('snap_'),
            'content_type' => $content_type,
            'content_id' => $content_id,
            'title' => $post->post_title,
            'content' => $post->post_content,
            'created_at' => current_time('c'),
        );
        
        $snapshots = get_option('ai_line_editor_snapshots', array());
        $snapshots[] = $snapshot;
        
        if (count($snapshots) > 50) {
            $snapshots = array_slice($snapshots, -50);
        }
        
        update_option('ai_line_editor_snapshots', $snapshots);
        
        return $snapshot;
    }
    
    public static function activate() {
        add_option('ai_line_editor_snapshots', array());
        flush_rewrite_rules();
    }
    
    public static function deactivate() {
        flush_rewrite_rules();
    }
}

register_activation_hook(__FILE__, array('AI_Line_Editor_WP', 'activate'));
register_deactivation_hook(__FILE__, array('AI_Line_Editor_WP', 'deactivate'));

AI_Line_Editor_WP::get_instance();