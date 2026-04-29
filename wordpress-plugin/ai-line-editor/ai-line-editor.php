<?php
/*
Plugin Name: AI LINE Website Editor
Plugin URI: https://github.com/peesaderd/ai-line-website-editor
Description: WordPress plugin for AI LINE Website Editor - enables API access for content management via REST API
Version: 1.0.0
Author: AI LINE Editor
License: MIT
*/

// Prevent direct access
if (!defined('ABSPATH')) {
    exit;
}

// Plugin version
define('AILE_VERSION', '1.0.0');

// Activation/Deactivation
register_activation_hook(__FILE__, 'aile_activate');
register_deactivation_hook(__FILE__, 'aile_deactivate');

function aile_activate() {
    add_option('aile_snapshots', array());
    flush_rewrite_rules();
}

function aile_deactivate() {
    flush_rewrite_rules();
}

// Add admin menu
add_action('admin_menu', 'aile_admin_menu');

function aile_admin_menu() {
    add_options_page(
        'AI LINE Editor',
        'AI LINE Editor',
        'manage_options',
        'ai-line-editor',
        'aile_settings_page'
    );
}

function aile_settings_page() {
    ?>
    <div class="wrap">
        <h1>AI LINE Website Editor</h1>
        <p>WordPress Connector Plugin</p>
        
        <h2>API Credentials</h2>
        <p>ใช้ข้อมูลต่อไปนี้เพื่อเชื่อมต่อกับ AI LINE Editor Server:</p>
        
        <table class="form-table">
            <tr>
                <th>Site URL:</th>
                <td><code><?php echo get_site_url(); ?></code></td>
            </tr>
            <tr>
                <th>REST API Base:</th>
                <td><code><?php echo get_site_url(); ?>/wp-json/aile/v1</code></td>
            </tr>
        </table>
        
        <h3>วิธีสร้าง App Password</h3>
        <ol>
            <li>ไปที่ Users → Profile</li>
            <li>เลื่อนลงไปที่ Application Passwords</li>
            <li>ใส่ชื่อ เช่น "AI LINE Editor"</li>
            <li>กด Generate</li>
            <li>Copy Username และ Password ที่ได้มา</li>
        </ol>
        
        <h3>Test Connection</h3>
        <p><a href="<?php echo get_site_url(); ?>/wp-json/aile/v1/verify" target="_blank">Test API</a></p>
    </div>
    <?php
}

// Create REST API endpoints
add_action('rest_api_init', 'aile_register_routes');

function aile_register_routes() {
    register_rest_route('aile/v1', '/verify', array(
        'methods' => 'GET',
        'callback' => 'aile_verify',
        'permission_callback' => function() {
            return current_user_can('edit_posts');
        }
    ));
    
    register_rest_route('aile/v1', '/posts', array(
        'methods' => 'GET',
        'callback' => 'aile_get_posts',
        'permission_callback' => function() {
            return current_user_can('edit_posts');
        }
    ));
    
    register_rest_route('aile/v1', '/posts/(?P<id>\d+)', array(
        'methods' => 'GET',
        'callback' => 'aile_get_post',
        'permission_callback' => function() {
            return current_user_can('edit_posts');
        }
    ));
    
    register_rest_route('aile/v1', '/posts/(?P<id>\d+)', array(
        'methods' => 'POST',
        'callback' => 'aile_update_post',
        'permission_callback' => function() {
            return current_user_can('edit_posts');
        }
    ));
    
    register_rest_route('aile/v1', '/pages', array(
        'methods' => 'GET',
        'callback' => 'aile_get_pages',
        'permission_callback' => function() {
            return current_user_can('edit_pages');
        }
    ));
}

function aile_verify() {
    return array(
        'success' => true,
        'message' => 'AI LINE Editor connected',
        'site_url' => get_site_url(),
        'wp_version' => get_bloginfo('version'),
        'plugin_version' => AILE_VERSION
    );
}

function aile_get_posts($request) {
    $per_page = $request->get_param('per_page') ?: 20;
    $args = array(
        'post_type' => 'post',
        'post_status' => 'any',
        'posts_per_page' => $per_page
    );
    
    $posts = get_posts($args);
    
    $results = array();
    foreach ($posts as $post) {
        $results[] = array(
            'id' => $post->ID,
            'title' => $post->post_title,
            'content' => $post->post_content,
            'status' => $post->post_status,
            'date' => $post->post_date
        );
    }
    
    return $results;
}

function aile_get_post($request) {
    $id = $request->get_param('id');
    $post = get_post($id);
    
    if (!$post) {
        return new WP_Error('not_found', 'Post not found', array('status' => 404));
    }
    
    return array(
        'id' => $post->ID,
        'title' => $post->post_title,
        'content' => $post->post_content,
        'status' => $post->post_status
    );
}

function aile_update_post($request) {
    $id = $request->get_param('id');
    $post = get_post($id);
    
    if (!$post) {
        return new WP_Error('not_found', 'Post not found', array('status' => 404));
    }
    
    $title = $request->get_param('title');
    $content = $request->get_param('content');
    $status = $request->get_param('status');
    
    $update_data = array('ID' => $id);
    if ($title) $update_data['post_title'] = $title;
    if ($content) $update_data['post_content'] = $content;
    if ($status) $update_data['post_status'] = $status;
    
    $result = wp_update_post($update_data);
    
    if (is_wp_error($result)) {
        return $result;
    }
    
    return array('success' => true, 'id' => $result);
}

function aile_get_pages($request) {
    $pages = get_pages(array('post_status' => 'any'));
    
    $results = array();
    foreach ($pages as $page) {
        $results[] = array(
            'id' => $page->ID,
            'title' => $page->post_title,
            'content' => $page->post_content,
            'status' => $page->post_status
        );
    }
    
    return $results;
}