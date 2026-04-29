<?php
/*
Plugin Name: AI LINE Editor
Plugin URI: https://github.com/peesaderd/ai-line-website-editor
Description: WordPress REST API for AI LINE Editor - Simple content management via LINE
Version: 1.0.0
Author: AI LINE Editor
*/

if (!defined('ABSPATH')) exit;

register_activation_hook(__FILE__, function() { flush_rewrite_rules(); });
register_deactivation_hook(__FILE__, function() { flush_rewrite_rules(); });

add_action('rest_api_init', function() {
    register_rest_route('aile/v1', '/verify', array(
        'methods' => 'GET',
        'callback' => function() {
            return array('success' => true, 'site' => get_site_url(), 'version' => '1.0');
        },
        'permission_callback' => '__return_true'
    ));
    
    // Get all posts
    register_rest_route('aile/v1', '/posts', array(
        'methods' => 'GET',
        'callback' => function() {
            $posts = get_posts(array('post_status' => 'any', 'posts_per_page' => 20));
            return array_map(function($p) {
                return array('id' => $p->ID, 'title' => $p->post_title, 'status' => $p->post_status);
            }, $posts);
        },
        'permission_callback' => '__return_true'
    ));
    
    // Get single post
    register_rest_route('aile/v1', '/posts/(?P<id>\d+)', array(
        'methods' => 'GET',
        'callback' => function($r) {
            $p = get_post($r['id']);
            if (!$p) return array('error' => 'Not found');
            return array('id' => $p->ID, 'title' => $p->post_title, 'content' => $p->post_content, 'status' => $p->post_status);
        },
        'permission_callback' => '__return_true'
    ));
    
    // Update post
    register_rest_route('aile/v1', '/posts/(?P<id>\d+)', array(
        'methods' => 'POST',
        'callback' => function($r) {
            $p = get_post($r['id']);
            if (!$p) return array('error' => 'Not found');
            
            $data = array('ID' => $r['id']);
            if (isset($r['title'])) $data['post_title'] = $r['title'];
            if (isset($r['content'])) $data['post_content'] = $r['content'];
            
            $result = wp_update_post($data);
            return is_wp_error($result) ? array('error' => $result->get_error_message()) : array('success' => true, 'id' => $result);
        },
        'permission_callback' => '__return_true'
    ));
    
    // Get pages
    register_rest_route('aile/v1', '/pages', array(
        'methods' => 'GET',
        'callback' => function() {
            $pages = get_pages(array('post_status' => 'any'));
            return array_map(function($p) {
                return array('id' => $p->ID, 'title' => $p->post_title, 'status' => $p->post_status);
            }, $pages);
        },
        'permission_callback' => '__return_true'
    ));
});