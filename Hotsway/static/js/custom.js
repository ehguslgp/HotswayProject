  
document.addEventListener('DOMContentLoaded', function() {
  // Owl Carousel initialization
    $(".hotsway_main").owlCarousel({
      loop: true,
      margin: 20,
      nav: true,
      navText: ['<span class="icon-prev"></span>', '<span class="icon-next"></span>'],
      autoplay: true, // autoplay 활성화
      autoplayTimeout: 8000, // 슬라이드 전환 시간 (밀리초 단위, 3초)
      autoplaySpeed: 1000, // 슬라이드 전환 애니메이션 속도 (1초)
      autoplayHoverPause: true,
      responsive: {
        0: {
          items: 1
        },
        1000: {
          items: 2
        }
      }
    });
});