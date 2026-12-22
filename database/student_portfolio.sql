-- MySQL dump 10.13  Distrib 8.0.38, for Win64 (x86_64)
--
-- Host: localhost    Database: student_portfolio
-- ------------------------------------------------------
-- Server version	8.0.38

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `portfolio_files`
--

DROP TABLE IF EXISTS `portfolio_files`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `portfolio_files` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `title` varchar(200) NOT NULL,
  `description` text,
  `cert_file` varchar(255) DEFAULT NULL,
  `is_education` tinyint(1) DEFAULT NULL,
  `is_project` tinyint(1) DEFAULT NULL,
  `is_skill` tinyint(1) DEFAULT NULL,
  `is_course` tinyint(1) DEFAULT NULL,
  `created_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `portfolio_files_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `portfolio_files`
--

LOCK TABLES `portfolio_files` WRITE;
/*!40000 ALTER TABLE `portfolio_files` DISABLE KEYS */;
INSERT INTO `portfolio_files` VALUES (4,1,'HTML','',NULL,0,0,1,0,'2026-08-03 06:12:12'),(5,1,'CSS','',NULL,0,0,1,0,'2026-08-03 06:12:12'),(6,1,'ML','',NULL,0,0,1,0,'2026-08-03 06:12:12');
/*!40000 ALTER TABLE `portfolio_files` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `share_links`
--

DROP TABLE IF EXISTS `share_links`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `share_links` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `token` varchar(36) NOT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `created_at` datetime DEFAULT NULL,
  `is_clicked` tinyint(1) DEFAULT NULL,
  `clicked_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token` (`token`),
  KEY `user_id` (`user_id`),
  CONSTRAINT `share_links_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `share_links`
--

LOCK TABLES `share_links` WRITE;
/*!40000 ALTER TABLE `share_links` DISABLE KEYS */;
INSERT INTO `share_links` VALUES (1,1,'6a8d931e-0387-420e-b32c-b34b78678fc2',1,'2026-08-03 06:10:10',0,NULL),(2,2,'c04f92e1-c897-4a10-8919-6c2db05b9be1',1,'2026-08-03 09:03:49',0,NULL);
/*!40000 ALTER TABLE `share_links` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `full_name` varchar(120) NOT NULL,
  `email` varchar(120) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `bio` text,
  `profile_pic` varchar(255) DEFAULT NULL,
  `dob` varchar(20) DEFAULT NULL,
  `contact` varchar(20) DEFAULT NULL,
  `address` text,
  `created_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'Azeil Mark','azeilify7@gmail.com','$2b$12$a3tHMxtKlkI7.5ft0Kwqce6MwtVAZzE7NWG7M6SzOmTDWOK2v/GIW','Tech Enthusiast','f2802ca8bf964b46ac071b1748172fe2.jpg','2002-08-20','4542568776','','2026-08-03 06:10:10'),(2,'Rini Singh','rini@gmail.com','$2b$12$jr.xmQaThcKd8g4UvkkTO.zv251AEJPhsCn7yYfSaDH9.TApzB2aC',NULL,NULL,NULL,NULL,NULL,'2026-08-03 09:03:49');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `view_requests`
--

DROP TABLE IF EXISTS `view_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `view_requests` (
  `id` int NOT NULL AUTO_INCREMENT,
  `share_link_id` int NOT NULL,
  `viewer_token` varchar(36) NOT NULL,
  `status` enum('pending','approved','rejected','expired') NOT NULL,
  `requested_at` datetime DEFAULT NULL,
  `expires_at` datetime NOT NULL,
  `access_expires_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `viewer_token` (`viewer_token`),
  KEY `share_link_id` (`share_link_id`),
  CONSTRAINT `view_requests_ibfk_1` FOREIGN KEY (`share_link_id`) REFERENCES `share_links` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `view_requests`
--

LOCK TABLES `view_requests` WRITE;
/*!40000 ALTER TABLE `view_requests` DISABLE KEYS */;
/*!40000 ALTER TABLE `view_requests` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-15 11:03:16
