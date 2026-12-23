jQuery( document ).ready(function( $ ) {


	"use strict";


    
        // jQuery UI tabs are only used on the Services page; guard the call so
        // pages without jQuery UI (or without a #tabs element) do not throw.
        if ($( "#tabs" ).length && typeof $.fn.tabs === "function") {
            $( "#tabs" ).tabs();
        }


        // Page loading animation

        $("#preloader").animate({
            'opacity': '0'
        }, 600, function(){
            setTimeout(function(){
                $("#preloader").css("visibility", "hidden").fadeOut();
            }, 300);
        });       

        $(window).scroll(function() {
          var scroll = $(window).scrollTop();
          var box = $('.header-text').height();
          var header = $('header').height();

          if (scroll >= box - header) {
            $("header").addClass("background-header");
          } else {
            $("header").removeClass("background-header");
          }
        });
		if ($('.owl-testimonials').length) {
            $('.owl-testimonials').owlCarousel({
                loop: true,
                nav: false,
                dots: true,
                items: 1,
                margin: 30,
                autoplay: false,
                smartSpeed: 700,
                autoplayTimeout: 6000,
                responsive: {
                    0: {
                        items: 1,
                        margin: 0
                    },
                    460: {
                        items: 1,
                        margin: 0
                    },
                    576: {
                        items: 2,
                        margin: 20
                    },
                    992: {
                        items: 2,
                        margin: 30
                    }
                }
            });
        }
        if ($('.owl-partners').length) {
            $('.owl-partners').owlCarousel({
                loop: true,
                nav: false,
                dots: true,
                items: 1,
                margin: 30,
                autoplay: false,
                smartSpeed: 700,
                autoplayTimeout: 6000,
                responsive: {
                    0: {
                        items: 1,
                        margin: 0
                    },
                    460: {
                        items: 1,
                        margin: 0
                    },
                    576: {
                        items: 4,
                        margin: 30
                    }
                }
            });
        }

        $(".Modern-Slider").slick({
            autoplay:true,
            autoplaySpeed:10000,
            speed:600,
            slidesToShow:1,
            slidesToScroll:1,
            pauseOnHover:false,
            dots:true,
            pauseOnDotsHover:true,
            cssEase:'linear',
           // fade:true,
            draggable:false,
            prevArrow:'<button class="PrevArrow"></button>',
            nextArrow:'<button class="NextArrow"></button>', 
        });

        function visible(partial) {
            var $t = partial,
                $w = jQuery(window),
                viewTop = $w.scrollTop(),
                viewBottom = viewTop + $w.height(),
                _top = $t.offset().top,
                _bottom = _top + $t.height(),
                compareTop = partial === true ? _bottom : _top,
                compareBottom = partial === true ? _top : _bottom;

            return ((compareBottom <= viewBottom) && (compareTop >= viewTop) && $t.is(':visible'));

        }

        $(window).scroll(function(){

          if(visible($('.count-digit')))
            {
              if($('.count-digit').hasClass('counter-loaded')) return;
              $('.count-digit').addClass('counter-loaded');
              
        $('.count-digit').each(function () {
          var $this = $(this);
          jQuery({ Counter: 0 }).animate({ Counter: $this.text() }, {
            duration: 3000,
            easing: 'swing',
            step: function () {
              $this.text(Math.ceil(this.Counter));
            }
          });
        });
        }
    })


    /* ---------------------------------------------------------
       CountRights enhancements (2026 sync)
       1. Anti-spam honeypot backup for any Formsubmit form that
          lacks one in the static HTML (belt-and-suspenders).
       2. Repair dead social icon links at runtime.
       3. GA4 'generate_lead' conversion events on every
          Formsubmit form submission.
    --------------------------------------------------------- */

    // 1. honeypot backup
    $('form[action*="formsubmit.co"]').each(function () {
        var form = $(this);
        if (!form.find('input[name="_honey"]').length) {
            form.append($('<div/>', {
                css: { position: 'absolute', left: '-9999px', top: '-9999px' },
                'aria-hidden': 'true'
            }).append($('<input/>', {
                type: 'text', name: '_honey', value: '',
                tabindex: -1, autocomplete: 'off'
            })));
        }
    });

    // 2. dead social icon links
    $('a[href="#"]').each(function () {
        var icon = $(this).find('i.fa-facebook, i.fa-twitter, i.fa-linkedin');
        if (icon.length) {
            var cls = icon.attr('class') || '';
            if (cls.indexOf('fa-facebook') > -1) {
                $(this).attr('href', 'https://www.facebook.com/countrights');
            } else if (cls.indexOf('fa-twitter') > -1) {
                $(this).attr('href', 'https://x.com/CountRights');
            } else if (cls.indexOf('fa-linkedin') > -1) {
                $(this).attr('href', 'https://www.linkedin.com/company/countrights');
            }
        }
    });

    // 3. GA4 lead conversion events
    $('form[action*="formsubmit.co"]').on('submit', function () {
        try {
            if (typeof gtag === 'function') {
                var formType = 'unknown';
                var t = $(this).find('input[name="Form Type"]').val();
                if (t) { formType = t; }
                var page = location.pathname || '/';
                gtag('event', 'generate_lead', {
                    'form_type': formType,
                    'page_path': page
                });
            }
        } catch (e) { /* analytics must never block a lead */ }
    });

});
