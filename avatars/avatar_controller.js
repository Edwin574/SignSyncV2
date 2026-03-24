/**
 * Avatar Controller for SignSync
 * 
 * Controls avatar animations for text-to-sign language conversion.
 * Uses a simple 2D avatar that can be extended with 3D models or more complex animations.
 */

class SignAvatar {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      throw new Error(`Canvas element with id "${canvasId}" not found`);
    }
    
    this.ctx = this.canvas.getContext('2d');
    this.options = {
      width: options.width || 400,
      height: options.height || 600,
      backgroundColor: options.backgroundColor || '#f0f0f0',
      ...options
    };
    
    this.canvas.width = this.options.width;
    this.canvas.height = this.options.height;
    
    // Animation state
    this.currentSign = null;
    this.animationFrame = 0;
    this.isAnimating = false;
    this.animationQueue = [];
    
    // Avatar parts (simplified 2D representation)
    this.avatarState = {
      head: { x: this.options.width / 2, y: 100, size: 60 },
      leftHand: { x: 150, y: 250, angle: 0 },
      rightHand: { x: 250, y: 250, angle: 0 },
      body: { x: this.options.width / 2, y: 350, width: 80, height: 200 }
    };
    
    // Sign language gesture database
    this.signDatabase = this.initializeSignDatabase();
    
    this.draw();
  }
  
  initializeSignDatabase() {
    /**
     * Initialize sign language gesture database.
     * In a production system, this would load from a file or API.
     */
    return {
      'hello': {
        frames: 30,
        keyframes: [
          { frame: 0, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } },
          { frame: 10, leftHand: { x: 180, y: 220, angle: -30 }, rightHand: { x: 220, y: 220, angle: 30 } },
          { frame: 20, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } }
        ]
      },
      'thanks': {
        frames: 25,
        keyframes: [
          { frame: 0, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } },
          { frame: 5, leftHand: { x: 140, y: 240, angle: -20 }, rightHand: { x: 260, y: 240, angle: 20 } },
          { frame: 15, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } }
        ]
      },
      'yes': {
        frames: 20,
        keyframes: [
          { frame: 0, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } },
          { frame: 10, leftHand: { x: 150, y: 230, angle: -45 }, rightHand: { x: 250, y: 230, angle: -45 } },
          { frame: 20, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } }
        ]
      },
      'no': {
        frames: 20,
        keyframes: [
          { frame: 0, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } },
          { frame: 10, leftHand: { x: 170, y: 250, angle: 45 }, rightHand: { x: 230, y: 250, angle: -45 } },
          { frame: 20, leftHand: { x: 150, y: 250, angle: 0 }, rightHand: { x: 250, y: 250, angle: 0 } }
        ]
      }
    };
  }
  
  draw() {
    // Clear canvas
    this.ctx.fillStyle = this.options.backgroundColor;
    this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
    
    // Draw avatar
    this.drawBody();
    this.drawHead();
    this.drawHands();
  }
  
  drawHead() {
    const { x, y, size } = this.avatarState.head;
    this.ctx.fillStyle = '#ffdbac';
    this.ctx.beginPath();
    this.ctx.arc(x, y, size / 2, 0, Math.PI * 2);
    this.ctx.fill();
    
    // Eyes
    this.ctx.fillStyle = '#000';
    this.ctx.beginPath();
    this.ctx.arc(x - 15, y - 5, 5, 0, Math.PI * 2);
    this.ctx.arc(x + 15, y - 5, 5, 0, Math.PI * 2);
    this.ctx.fill();
  }
  
  drawBody() {
    const { x, y, width, height } = this.avatarState.body;
    this.ctx.fillStyle = '#4a90e2';
    this.ctx.fillRect(x - width / 2, y, width, height);
  }
  
  drawHands() {
    const left = this.avatarState.leftHand;
    const right = this.avatarState.rightHand;
    
    this.ctx.fillStyle = '#ffdbac';
    
    // Left hand
    this.ctx.save();
    this.ctx.translate(left.x, left.y);
    this.ctx.rotate(left.angle * Math.PI / 180);
    this.ctx.fillRect(-15, -10, 30, 20);
    this.ctx.restore();
    
    // Right hand
    this.ctx.save();
    this.ctx.translate(right.x, right.y);
    this.ctx.rotate(right.angle * Math.PI / 180);
    this.ctx.fillRect(-15, -10, 30, 20);
    this.ctx.restore();
  }
  
  animateSign(signName) {
    const sign = this.signDatabase[signName.toLowerCase()];
    
    if (!sign) {
      console.warn(`Sign "${signName}" not found in database`);
      return Promise.resolve();
    }
    
    return new Promise((resolve) => {
      this.currentSign = sign;
      this.animationFrame = 0;
      this.isAnimating = true;
      
      const animate = () => {
        if (this.animationFrame >= sign.frames) {
          this.isAnimating = false;
          this.currentSign = null;
          this.animationFrame = 0;
          this.draw();
          resolve();
          return;
        }
        
        // Interpolate between keyframes
        this.updateAvatarState(sign);
        this.draw();
        
        this.animationFrame++;
        requestAnimationFrame(animate);
      };
      
      animate();
    });
  }
  
  updateAvatarState(sign) {
    // Find current and next keyframes
    let currentKeyframe = sign.keyframes[0];
    let nextKeyframe = sign.keyframes[1];
    
    for (let i = 0; i < sign.keyframes.length - 1; i++) {
      if (this.animationFrame >= sign.keyframes[i].frame && 
          this.animationFrame < sign.keyframes[i + 1].frame) {
        currentKeyframe = sign.keyframes[i];
        nextKeyframe = sign.keyframes[i + 1];
        break;
      }
    }
    
    // Interpolate
    const frameDiff = nextKeyframe.frame - currentKeyframe.frame;
    const currentFrame = this.animationFrame - currentKeyframe.frame;
    const t = frameDiff > 0 ? currentFrame / frameDiff : 0;
    
    if (currentKeyframe.leftHand) {
      this.avatarState.leftHand = {
        x: this.lerp(currentKeyframe.leftHand.x, nextKeyframe.leftHand.x, t),
        y: this.lerp(currentKeyframe.leftHand.y, nextKeyframe.leftHand.y, t),
        angle: this.lerp(currentKeyframe.leftHand.angle, nextKeyframe.leftHand.angle, t)
      };
    }
    
    if (currentKeyframe.rightHand) {
      this.avatarState.rightHand = {
        x: this.lerp(currentKeyframe.rightHand.x, nextKeyframe.rightHand.x, t),
        y: this.lerp(currentKeyframe.rightHand.y, nextKeyframe.rightHand.y, t),
        angle: this.lerp(currentKeyframe.rightHand.angle, nextKeyframe.rightHand.angle, t)
      };
    }
  }
  
  lerp(a, b, t) {
    return a + (b - a) * t;
  }
  
  async animateText(text) {
    /**
     * Animate avatar for a text string.
     * Splits text into words and animates each sign.
     */
    const words = text.toLowerCase().split(/\s+/);
    
    for (const word of words) {
      if (this.signDatabase[word]) {
        await this.animateSign(word);
        // Pause between words
        await this.sleep(300);
      }
    }
  }
  
  sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
  
  addSign(signName, signData) {
    /**
     * Add a new sign to the database.
     */
    this.signDatabase[signName.toLowerCase()] = signData;
  }
  
  getAvailableSigns() {
    return Object.keys(this.signDatabase);
  }
}

// Export for use in modules
if (typeof module !== 'undefined' && module.exports) {
  module.exports = SignAvatar;
}







